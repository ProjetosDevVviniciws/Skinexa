"""Orquestração da importação relacional de coleções da CSGO-API."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from enum import StrEnum

from sqlalchemy.engine import Connection, Engine

from skinexa.database.queries.colecoes_catalogo import (
    obter_colecao_catalogo_por_id_externo,
)
from skinexa.database.queries.itens_catalogo import resolver_variantes_por_skin_ids
from skinexa.database.queries.itens_colecoes_catalogo import obter_vinculos_por_itens
from skinexa.services.catalogo.associacoes_itens_colecoes import (
    associar_itens_colecao_catalogo,
)

from skinexa.services.catalogo.validacao_colecoes import ColecaoPreparada

class FaseImportacaoLote(StrEnum):
    """Fases observáveis do wrapper transacional."""

    ABERTURA = "abertura"
    PROCESSAMENTO = "processamento"
    COMMIT = "commit"
    LIBERACAO = "liberação após commit"

class ErroCommitLote(RuntimeError):
    """Identifica uma exceção originada na chamada ao commit."""

    erro_liberacao: BaseException | None = None

@dataclass(frozen=True)
class EstadoLoteColecoes:
    """Estado das coleções e variantes abrangidas pelo lote."""

    colecoes: dict[tuple[str, str], tuple]
    variantes: dict[str, list[int]]
    vinculos: set[tuple[int, int, str]]

def ler_estado_lote_colecoes(
    conexao: Connection, lote: Sequence[ColecaoPreparada]
) -> EstadoLoteColecoes | None:
    """Obtém os metadados e verifica os vínculos de todas as variantes."""
    
    colecoes = {}
    variantes = resolver_variantes_por_skin_ids(
        conexao, {skin_id for _, skin_ids in lote for skin_id in skin_ids}
    )
    vinculos_esperados = set()
    for colecao, skin_ids in lote:
        registro = obter_colecao_catalogo_por_id_externo(
            conexao, fonte=colecao.fonte, id_externo=colecao.id_externo
        )
        if registro is None:
            return None
        colecoes[colecao.fonte, colecao.id_externo] = tuple(
            registro[campo]
            for campo in ("id", "fonte", "id_externo", "nome", "tipo_colecao", "url_imagem")
        )
        vinculos_esperados.update(
            (item_id, registro["id"])
            for skin_id in skin_ids
            for item_id in variantes.get(skin_id, [])
        )

    vinculos = obter_vinculos_por_itens(
        conexao, {item_id for ids in variantes.values() for item_id in ids}
    )
    if {(item, colecao) for item, colecao, _ in vinculos} != vinculos_esperados:
        return None

    return EstadoLoteColecoes(colecoes, variantes, vinculos)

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
    informar_estado: Callable[[dict[str, int], EstadoLoteColecoes | None], None]
    | None = None,
) -> dict[str, int]:
    """Grava em uma transação um lote já validado e ordenado globalmente.

    A camada operacional deve preparar o conjunto completo antes de
    dividi-lo. O resumo só é devolvido após o commit do lote.
    O observador opcional recebe a fase antes de cada transição.
    """
    
    if informar_fase is not None:
        informar_fase(FaseImportacaoLote.ABERTURA)

    erro_commit = None
    try:
        with engine.begin() as conexao:
            if informar_fase is not None:
                informar_fase(FaseImportacaoLote.PROCESSAMENTO)

            resumo = _persistir_lote_colecoes_preparadas(conexao, colecoes)
            if informar_estado is not None:
                informar_estado(resumo, ler_estado_lote_colecoes(conexao, colecoes))
            if informar_fase is not None:
                informar_fase(FaseImportacaoLote.COMMIT)
            try:
                conexao.commit()
            except Exception as erro:
                if informar_estado is None:
                    raise
                erro_commit = ErroCommitLote("Falha na chamada ao commit.")
                raise erro_commit from erro
            if informar_fase is not None:
                informar_fase(FaseImportacaoLote.LIBERACAO)
    except (Exception, KeyboardInterrupt) as erro:
        if erro_commit is not None and erro is not erro_commit:
            erro_commit.erro_liberacao = erro
            raise erro_commit from erro_commit.__cause__
        raise

    return resumo