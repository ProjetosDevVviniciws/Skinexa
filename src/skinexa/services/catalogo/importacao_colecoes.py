"""Orquestração da importação relacional de coleções da CSGO-API."""

from typing import Any

from sqlalchemy.engine import Connection, Engine

from skinexa.integrations.catalogo.normalizador_colecoes_csgo_api import (
    extrair_skin_ids_colecao_csgo_api,
    normalizar_colecao_csgo_api,
)

from skinexa.services.catalogo.associacoes_itens_colecoes import (
    associar_itens_colecao_catalogo,
)

def importar_colecao_csgo_api(
    conexao: Connection,
    registro: dict[str, Any],
) -> tuple[int, int, int]:
    """
    Processa uma coleção e seus relacionamentos comerciais.

    Normaliza a coleção e extrai seus skin_ids antes
    de iniciar as operações de persistência.

    Retorna:
        - ID interno da coleção;
        - quantidade de relacionamentos processados;
        - quantidade de skin_ids sem correspondência.

    A conexão e a transação são controladas pelo chamador.
    """

    colecao = normalizar_colecao_csgo_api(
        registro
    )

    skin_ids = extrair_skin_ids_colecao_csgo_api(
        registro
    )

    return associar_itens_colecao_catalogo(
        conexao,
        colecao,
        skin_ids,
    )
    
def importar_lote_colecoes_csgo_api(
    conexao: Connection,
    registros: list[dict[str, Any]],
) -> dict[str, int]:
    """
    Processa um lote de coleções da CSGO-API.

    Antes da persistência, valida:
        - A estrutura de todos os registros;
        - A identidade única de cada coleção;
        - A associação exclusiva de cada skin_id
          a uma coleção dentro do lote.

    Retorna um resumo dos registros processados.

    A conexão e a transação são controladas pelo chamador.
    """

    if not isinstance(registros, list):
        raise ValueError(
            "O lote de coleções deve ser uma lista."
        )

    identidades: set[tuple[str, str]] = set()

    colecao_por_skin_id: dict[str, tuple[str, str]] = {}

    for indice, registro in enumerate(registros):
        colecao = normalizar_colecao_csgo_api(
            registro
        )

        skin_ids = extrair_skin_ids_colecao_csgo_api(
            registro
        )

        identidade = (
            colecao.fonte,
            colecao.id_externo,
        )

        if identidade in identidades:
            raise ValueError(
                "Coleção duplicada no lote: "
                f"{colecao.fonte}:{colecao.id_externo} "
                f"(posição {indice})."
            )

        identidades.add(identidade)

        for skin_id in skin_ids:
            identidade_anterior = (
                colecao_por_skin_id.get(skin_id)
            )

            if (
                identidade_anterior is not None
                and identidade_anterior != identidade
            ):
                raise ValueError(
                    "Conflito de coleção para a skin "
                    f"{skin_id}: associada a "
                    f"{identidade_anterior} e "
                    f"{identidade}."
                )

            colecao_por_skin_id[skin_id] = identidade

    resumo = {
        "colecoes_processadas": 0,
        "relacionamentos_processados": 0,
        "skin_ids_sem_correspondencia": 0,
    }

    for registro in registros:
        (
            colecao_id,
            total_relacionamentos,
            total_sem_correspondencia,
        ) = importar_colecao_csgo_api(
            conexao,
            registro,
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

def importar_lote_colecoes_csgo_api_transacional(
    engine: Engine,
    registros: list[dict[str, Any]],
) -> dict[str, int]:
    """
    Executa a importação de um lote em uma única transação.

    Todas as consultas, bloqueios e persistências
    utilizam a mesma conexão transacional.

    Em caso de exceção, o contexto transacional
    realiza rollback automaticamente.

    O commit ocorre somente quando todo o lote
    termina sem exceções.

    Não realiza requisições HTTP nem controla
    a divisão dos registros em lotes menores.
    """

    with engine.begin() as conexao:
        return importar_lote_colecoes_csgo_api(
            conexao,
            registros,
        )