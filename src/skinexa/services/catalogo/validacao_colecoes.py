"""Validação das regras de negócio das coleções da CSGO-API."""

from typing import Any

from skinexa.dto.catalogo.colecoes import ColecaoCatalogoDTO
from skinexa.integrations.catalogo.normalizador_colecoes_csgo_api import (
    normalizar_colecao_com_skin_ids_csgo_api,
)

type ColecaoPreparada = tuple[ColecaoCatalogoDTO, set[str]]

def validar_colecoes_csgo_api(
    registros: list[dict[str, Any]],
) -> None:
    """
    Valida a integridade de um conjunto de coleções.

    Verifica:
        - Estrutura válida de todos os registros;
        - Identidades únicas de coleções;
        - Exclusividade de cada skin_id entre coleções.

    Uma skin-base não pode pertencer a duas coleções
    distintas da mesma fonte.

    Não consulta nem modifica o banco de dados.

    Deve ser executada sobre o conjunto completo
    antes de dividi-lo em lotes de importação.
    """

    preparar_colecoes_csgo_api(registros)

def preparar_colecoes_csgo_api(
    registros: list[dict[str, Any]],
) -> list[ColecaoPreparada]:
    """Valida o conjunto e retorna coleções e skins normalizadas."""

    if not isinstance(registros, list):
        raise ValueError(
            "O lote de coleções deve ser uma lista."
        )

    identidades: set[tuple[str, str]] = set()

    colecao_por_skin_id: dict[
        str, tuple[str, str]
    ] = {}

    colecoes = []

    for indice, registro in enumerate(registros):
        colecao, skin_ids = normalizar_colecao_com_skin_ids_csgo_api(registro)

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

        colecoes.append((colecao, skin_ids))

    return colecoes