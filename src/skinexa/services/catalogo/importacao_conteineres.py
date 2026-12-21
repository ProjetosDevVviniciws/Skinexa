"""Preparação global e importação transacional dos contêineres da CSGO-API."""

from collections.abc import Sequence
from itertools import batched, islice
from typing import Any

from sqlalchemy.engine import Engine

from skinexa.dto.catalogo.conteineres import (
    ConteinerCatalogoDTO,
    ConteinerComConteudosPreparadoDTO,
    ConteudoConteinerPreparadoDTO,
)
from skinexa.integrations.catalogo.normalizador_conteineres_csgo_api import (
    normalizar_conteiner_csgo_api,
    validar_campos_conteiner_csgo_api,
)
from skinexa.integrations.catalogo.normalizador_conteudos_csgo_api import (
    normalizar_conteudo_csgo_api_sem_vinculo,
    validar_conteudo_preparado_csgo_api,
    validar_id_conteiner_catalogo,
    vincular_conteudo_preparado_ao_conteiner,
)
from skinexa.services.catalogo.conteineres import (
    persistir_conteiner_csgo_api_com_item_catalogo,
    validar_conteiner_csgo_api_sem_item_catalogo,
)
from skinexa.services.catalogo.conteudos import persistir_conteudo_conteiner_catalogo

TAMANHO_LOTE = 100

def _identidade_conteiner(conteiner: ConteinerCatalogoDTO) -> tuple[str, str]:
    return conteiner.fonte, conteiner.id_externo

def _validar_unicidade_conteiner(
    conteiner: ConteinerCatalogoDTO,
    identidades: set[tuple[str, str]],
    indice: int,
) -> None:
    identidade = _identidade_conteiner(conteiner)
    if identidade in identidades:
        raise ValueError(
            f"Contêiner duplicado: {conteiner.fonte}:{conteiner.id_externo} "
            f"(posição {indice})."
        )
    identidades.add(identidade)

def _normalizar_conteineres_unicos(
    registros: list[dict[str, Any]],
) -> list[tuple[ConteinerCatalogoDTO, dict[str, Any]]]:
    if not isinstance(registros, list):
        raise TypeError("Os registros de contêineres devem formar uma lista.")

    identidades = set()
    normalizados = []
    for indice, registro in enumerate(registros):
        conteiner = normalizar_conteiner_csgo_api(registro)
        _validar_unicidade_conteiner(conteiner, identidades, indice)
        normalizados.append((conteiner, registro))

    return normalizados

def preparar_lotes_conteineres_csgo_api(
    registros: list[dict[str, Any]],
) -> list[tuple[ConteinerCatalogoDTO, ...]]:
    """Valida a entrada completa em memória e devolve lotes materializados em ordem."""
    
    normalizados = _normalizar_conteineres_unicos(registros)
    ordenados = sorted(
        (conteiner for conteiner, _ in normalizados),
        key=_identidade_conteiner,
    )
    return list(batched(ordenados, TAMANHO_LOTE))

def _identidade_conteudo(
    conteudo: ConteudoConteinerPreparadoDTO,
) -> tuple[str, str, str]:
    return conteudo.fonte, conteudo.id_externo_conteudo, conteudo.tipo_conteudo

def _validar_unicidade_conteudos(
    conteiner: ConteinerCatalogoDTO,
    conteudos: Sequence[ConteudoConteinerPreparadoDTO],
) -> None:
    identidades = set()
    for conteudo in conteudos:
        identidade = _identidade_conteudo(conteudo)
        if identidade in identidades:
            raise ValueError(
                f"Conteúdo duplicado no contêiner {conteiner.fonte}:{conteiner.id_externo}: "
                f"{conteudo.fonte}:{conteudo.id_externo_conteudo} ({conteudo.tipo_conteudo})."
            )
        identidades.add(identidade)

def _preparar_conteudos(
    conteiner: ConteinerCatalogoDTO, registro: dict[str, Any]
) -> tuple[ConteudoConteinerPreparadoDTO, ...]:
    conteudos = []
    for tipo in ("contains", "contains_rare"):
        registros = registro.get(tipo)
        if registros is None:
            continue
        if not isinstance(registros, list):
            raise TypeError(
                f"O campo {tipo} do contêiner {conteiner.id_externo} deve ser uma lista."
            )
        conteudos.extend(
            normalizar_conteudo_csgo_api_sem_vinculo(item, tipo_conteudo=tipo)
            for item in registros
        )

    _validar_unicidade_conteudos(conteiner, conteudos)
    return tuple(sorted(conteudos, key=_identidade_conteudo))

def preparar_lotes_conteineres_com_conteudos_csgo_api(
    registros: list[dict[str, Any]],
) -> list[tuple[ConteinerComConteudosPreparadoDTO, ...]]:
    """Prepara e valida todos os contêineres e conteúdos antes de dividir em lotes."""
    
    normalizados = _normalizar_conteineres_unicos(registros)
    preparados = [
        ConteinerComConteudosPreparadoDTO(
            conteiner, _preparar_conteudos(conteiner, registro)
        )
        for conteiner, registro in normalizados
    ]
    preparados.sort(key=lambda grupo: _identidade_conteiner(grupo.conteiner))
    return list(batched(preparados, TAMANHO_LOTE))

def _materializar_lote[T](lote: Sequence[T]) -> tuple[T, ...]:
    if not isinstance(lote, Sequence) or isinstance(
        lote, (str, bytes, bytearray, memoryview)
    ):
        raise TypeError("O lote deve ser uma sequência de contêineres preparados.")
    materializados = tuple(islice(lote, TAMANHO_LOTE + 1))
    if len(materializados) > TAMANHO_LOTE:
        raise ValueError(f"O lote deve conter no máximo {TAMANHO_LOTE} contêineres.")
    return materializados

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
    
    conteineres = _materializar_lote(lote)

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

def _validar_lote_integrado(
    grupos: tuple[ConteinerComConteudosPreparadoDTO, ...],
) -> None:
    identidades = set()
    for indice, grupo in enumerate(grupos):
        if not isinstance(grupo, ConteinerComConteudosPreparadoDTO):
            raise TypeError(
                "Cada elemento do lote deve ser um ConteinerComConteudosPreparadoDTO."
            )
        conteiner = grupo.conteiner
        if not isinstance(conteiner, ConteinerCatalogoDTO):
            raise TypeError(
                "O contêiner do agrupamento deve ser um ConteinerCatalogoDTO."
            )
        if type(grupo.conteudos) is not tuple:
            raise TypeError("Os conteúdos preparados devem formar uma tupla.")

        if not isinstance(conteiner.fonte, str):
            raise ValueError("A fonte do contêiner é inválida.")
        validar_conteiner_csgo_api_sem_item_catalogo(conteiner)
        validar_campos_conteiner_csgo_api(conteiner)
        _validar_unicidade_conteiner(conteiner, identidades, indice)

        for conteudo in grupo.conteudos:
            if not isinstance(conteudo, ConteudoConteinerPreparadoDTO):
                raise TypeError(
                    "Cada conteúdo deve ser um ConteudoConteinerPreparadoDTO."
                )
            validar_conteudo_preparado_csgo_api(conteudo)
        _validar_unicidade_conteudos(conteiner, grupo.conteudos)

def importar_lote_conteineres_com_conteudos_preparados_csgo_api_transacional(
    engine: Engine,
    lote: Sequence[ConteinerComConteudosPreparadoDTO],
) -> dict[str, int]:
    """Persiste um lote integrado preparado globalmente, com um único escritor.

    A validação em memória precede a abertura da transação. Contêineres e
    conteúdos compartilham uma conexão por lote. O resumo inclui registros
    reencontrados e só retorna se o contexto encerrar sem expor exceção.
    Uma falha no commit pode deixar o resultado incerto; falhas internas
    tratadas pelo pool podem ser invisíveis ao serviço.
    """
    
    grupos = _materializar_lote(lote)
    _validar_lote_integrado(grupos)

    if grupos:
        with engine.begin() as conexao:
            for grupo in grupos:
                conteiner_id = persistir_conteiner_csgo_api_com_item_catalogo(
                    conexao, grupo.conteiner
                )
                validar_id_conteiner_catalogo(conteiner_id)
                for preparado in grupo.conteudos:
                    conteudo = vincular_conteudo_preparado_ao_conteiner(
                        preparado, conteiner_catalogo_id=conteiner_id
                    )
                    persistir_conteudo_conteiner_catalogo(conexao, conteudo)

    return {
        "conteineres_processados": len(grupos),
        "conteudos_processados": sum(len(grupo.conteudos) for grupo in grupos),
    }