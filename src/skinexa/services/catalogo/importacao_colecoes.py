"""Orquestração da importação relacional de coleções da CSGO-API."""

from typing import Any

from sqlalchemy.engine import Connection, Engine

from skinexa.integrations.catalogo.normalizador_colecoes_csgo_api import (
    normalizar_colecao_com_skin_ids_csgo_api,
)

from skinexa.services.catalogo.associacoes_itens_colecoes import (
    associar_itens_colecao_catalogo,
)

from skinexa.services.catalogo.validacao_colecoes import (
    preparar_colecoes_csgo_api,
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

    colecao, skin_ids = normalizar_colecao_com_skin_ids_csgo_api(registro)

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

    Processa as coleções em ordem de (fonte, id_externo) normalizados
    e retorna um resumo dos registros processados.

    A conexão e a transação são controladas pelo chamador.
    """

    colecoes = preparar_colecoes_csgo_api(registros)
    colecoes.sort(key=lambda entrada: (entrada[0].fonte, entrada[0].id_externo))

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