"""Orquestração da importação relacional de coleções da CSGO-API."""

from collections.abc import Callable, Sequence
from enum import StrEnum

from sqlalchemy.engine import Connection, Engine

from skinexa.services.catalogo.associacoes_itens_colecoes import (
    associar_itens_colecao_catalogo,
)

from skinexa.services.catalogo.validacao_colecoes import ColecaoPreparada

class FaseImportacaoLote(StrEnum):
    """Fases observáveis do wrapper transacional."""

    ABERTURA = "abertura"
    PROCESSAMENTO = "processamento"
    COMMIT = "commit ou encerramento"

def _persistir_lote_colecoes_preparadas(
    conexao: Connection,
    colecoes: Sequence[ColecaoPreparada],
) -> dict[str, int]:
    """Persiste as coleções já preparadas na ordem recebida."""
    resumo = {
        "colecoes_processadas": 0,
        "relacionamentos_processados": 0,
        "skin_ids_sem_correspondencia": 0,
    }

    for colecao, skin_ids in colecoes:
        (
            colecao_id,
            total_relacionamentos,
            total_sem_correspondencia,
        ) = associar_itens_colecao_catalogo(
            conexao,
            colecao,
            skin_ids,
        )

        if (
            not isinstance(colecao_id, int)
            or isinstance(colecao_id, bool)
            or colecao_id <= 0
        ):
            raise RuntimeError(
                "ID interno de coleção inválido "
                "durante a importação do lote."
            )

        for valor in (
            total_relacionamentos,
            total_sem_correspondencia,
        ):
            if (
                not isinstance(valor, int)
                or isinstance(valor, bool)
                or valor < 0
            ):
                raise RuntimeError(
                    "Quantidade inválida no resumo "
                    "da importação."
                )

        resumo["colecoes_processadas"] += 1

        resumo["relacionamentos_processados"] += (
            total_relacionamentos
        )

        resumo["skin_ids_sem_correspondencia"] += (
            total_sem_correspondencia
        )

    return resumo

def importar_lote_colecoes_preparadas_csgo_api_transacional(
    engine: Engine,
    colecoes: Sequence[ColecaoPreparada],
    *,
    informar_fase: Callable[[FaseImportacaoLote], None] | None = None,
) -> dict[str, int]:
    """Grava em uma transação um lote já validado e ordenado globalmente.

    A camada operacional deve preparar o conjunto completo antes de
    dividi-lo. O resumo só é devolvido após o commit do lote.
    O observador opcional recebe a fase antes de cada transição.
    """
    if informar_fase is not None:
        informar_fase(FaseImportacaoLote.ABERTURA)

    with engine.begin() as conexao:
        if informar_fase is not None:
            informar_fase(FaseImportacaoLote.PROCESSAMENTO)

        resumo = _persistir_lote_colecoes_preparadas(conexao, colecoes)
        if informar_fase is not None:
            informar_fase(FaseImportacaoLote.COMMIT)

    return resumo