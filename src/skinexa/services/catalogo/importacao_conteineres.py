"""Preparação global e importação transacional dos contêineres da CSGO-API."""

from collections.abc import Sequence
from itertools import batched, islice
from typing import Any

from sqlalchemy.engine import Engine

from skinexa.dto.catalogo.conteineres import ConteinerCatalogoDTO
from skinexa.integrations.catalogo.normalizador_conteineres_csgo_api import (
    normalizar_conteiner_csgo_api,
)
from skinexa.services.catalogo.conteineres import (
    persistir_conteiner_csgo_api_com_item_catalogo,
    validar_conteiner_csgo_api_sem_item_catalogo,
)

TAMANHO_LOTE = 100

def preparar_lotes_conteineres_csgo_api(
    registros: list[dict[str, Any]],
) -> list[tuple[ConteinerCatalogoDTO, ...]]:
    """Valida a entrada completa em memória e devolve lotes materializados em ordem."""
    if not isinstance(registros, list):
        raise TypeError("Os registros de contêineres devem formar uma lista.")

    por_identidade = {}
    for indice, registro in enumerate(registros):
        conteiner = normalizar_conteiner_csgo_api(registro)
        identidade = (conteiner.fonte, conteiner.id_externo)
        if identidade in por_identidade:
            raise ValueError(
                f"Contêiner duplicado: {conteiner.fonte}:{conteiner.id_externo} "
                f"(posição {indice})."
            )
        por_identidade[identidade] = conteiner

    ordenados = (por_identidade[chave] for chave in sorted(por_identidade))
    return list(batched(ordenados, TAMANHO_LOTE))

def importar_lote_conteineres_preparados_csgo_api_transacional(
    engine: Engine,
    lote: Sequence[ConteinerCatalogoDTO],
) -> dict[str, int]:
    """Persiste um lote da preparação global, com um único escritor.

    O lote deve vir de preparar_lotes_conteineres_csgo_api(), que normaliza
    os DTOs e verifica a unicidade no conjunto completo antes da divisão.
    Cada lote não vazio usa uma transação independente. O resumo inclui
    registros já existentes e só retorna se o contexto encerrar sem expor
    exceção. Falhas tratadas internamente pelo pool podem ser invisíveis ao
    serviço. Uma falha no commit pode deixar o resultado incerto.
    """
    if not isinstance(lote, Sequence) or isinstance(
        lote, (str, bytes, bytearray, memoryview)
    ):
        raise TypeError("O lote deve ser uma sequência de contêineres preparados.")
    conteineres = tuple(islice(lote, TAMANHO_LOTE + 1))
    if len(conteineres) > TAMANHO_LOTE:
        raise ValueError(f"O lote deve conter no máximo {TAMANHO_LOTE} contêineres.")

    if not all(
        isinstance(conteiner, ConteinerCatalogoDTO) for conteiner in conteineres
    ):
        raise TypeError("Cada elemento do lote deve ser um ConteinerCatalogoDTO.")

    if conteineres:
        for conteiner in conteineres:
            validar_conteiner_csgo_api_sem_item_catalogo(conteiner)

        with engine.begin() as conexao:
            for conteiner in conteineres:
                persistir_conteiner_csgo_api_com_item_catalogo(conexao, conteiner)

    return {"conteineres_processados": len(conteineres)}