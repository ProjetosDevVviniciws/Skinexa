from typing import Any

from sqlalchemy import text, bindparam
from sqlalchemy.engine import Connection

def obter_vinculos_por_itens(
    conexao: Connection, itens: set[int]
) -> set[tuple[int, int, str]]:
    """Lê os vínculos das variantes na visão consistente do chamador."""
    if not itens:
        return set()

    consulta = text(
        """
        SELECT item_catalogo_id, colecao_catalogo_id, fonte_relacao
        FROM itens_colecoes_catalogo
        WHERE item_catalogo_id IN :itens
        """
    ).bindparams(bindparam("itens", expanding=True))
    return {
        (linha.item_catalogo_id, linha.colecao_catalogo_id, linha.fonte_relacao)
        for linha in conexao.execute(consulta, {"itens": sorted(itens)})
    }

def inserir_ou_preservar_relacao_item_colecao(
    conexao: Connection,
    *,
    item_catalogo_id: int,
    colecao_catalogo_id: int,
    fonte_relacao: str,
) -> None:
    """
    Insere uma associação entre item e coleção.

    Preserva a associação existente quando o par
    item/coleção já está cadastrado.
    """

    if item_catalogo_id <= 0:
        raise ValueError(
            "O ID do item deve ser maior que zero."
        )

    if colecao_catalogo_id <= 0:
        raise ValueError(
            "O ID da coleção deve ser maior que zero."
        )

    fonte_normalizada = fonte_relacao.strip()

    if not fonte_normalizada:
        raise ValueError(
            "A fonte da relação não pode ser vazia."
        )

    consulta = text(
        """
        INSERT INTO itens_colecoes_catalogo (
            item_catalogo_id,
            colecao_catalogo_id,
            fonte_relacao
        )
        VALUES (
            :item_catalogo_id,
            :colecao_catalogo_id,
            :fonte_relacao
        )
        ON DUPLICATE KEY UPDATE
            fonte_relacao = fonte_relacao
        """
    )

    conexao.execute(
        consulta,
        {
            "item_catalogo_id": item_catalogo_id,
            "colecao_catalogo_id": colecao_catalogo_id,
            "fonte_relacao": fonte_normalizada,
        },
    )

def listar_colecoes_por_item_catalogo(
    conexao: Connection,
    *,
    item_catalogo_id: int,
) -> list[dict[str, Any]]:
    """Lista as coleções vinculadas a um item comercial."""

    if item_catalogo_id <= 0:
        return []

    consulta = text(
        """
        SELECT
            c.id,
            c.fonte,
            c.id_externo,
            c.nome,
            c.tipo_colecao,
            c.url_imagem,
            ic.fonte_relacao,
            ic.criado_em AS relacao_criada_em
        FROM itens_colecoes_catalogo AS ic
        INNER JOIN colecoes_catalogo AS c
            ON c.id = ic.colecao_catalogo_id
        WHERE ic.item_catalogo_id = :item_catalogo_id
        ORDER BY
            c.nome ASC,
            c.id ASC
        """
    )

    resultado = conexao.execute(
        consulta,
        {
            "item_catalogo_id": item_catalogo_id,
        },
    )

    return [
        dict(registro._mapping)
        for registro in resultado
    ]

def contar_relacoes_itens_colecoes_catalogo(
    conexao: Connection,
) -> int:
    """Retorna a quantidade total de associações cadastradas."""

    consulta = text(
        """
        SELECT COUNT(*)
        FROM itens_colecoes_catalogo
        """
    )

    resultado = conexao.execute(
        consulta
    ).scalar_one()

    return int(resultado)

def obter_colecoes_catalogo_por_skin_ids(
    conexao: Connection,
    skin_ids: set[str],
    *,
    app_id: int = 730,
) -> dict[str, list[int]]:
    """
    Consulta as coleções já associadas a cada skin_id.

    Considera todos os itens comerciais que compartilham
    o mesmo skin_id da CSGO-API.

    Utiliza as colunas geradas fonte_origem e
    skin_id_origem para localizar os itens comerciais.

    Retorna:
        skin_id -> lista de IDs internos de coleções.

    Uma lista com mais de uma coleção indica um possível
    conflito de exclusividade que deverá ser analisado.

    Utiliza SELECT ... FOR UPDATE para consultar os
    relacionamentos existentes sob bloqueio transacional.

    Não modifica registros e não gerencia transações.
    """

    if app_id <= 0:
        raise ValueError(
            "O app_id deve ser maior que zero."
        )

    if not isinstance(skin_ids, set):
        raise ValueError(
            "Os skin_ids devem ser fornecidos como um conjunto."
        )

    ids_normalizados: set[str] = set()

    for skin_id in skin_ids:
        if not isinstance(skin_id, str):
            raise ValueError(
                "Todos os skin_ids devem ser strings."
            )

        identificador = skin_id.strip()

        if not identificador:
            raise ValueError(
                "O skin_id não pode ser vazio."
            )

        ids_normalizados.add(identificador)

    if not ids_normalizados:
        return {}

    consulta = text(
       """
        SELECT
            i.skin_id_origem AS skin_id,
            c.id AS colecao_catalogo_id

        FROM itens_catalogo AS i

        INNER JOIN itens_colecoes_catalogo AS ic
            ON ic.item_catalogo_id = i.id

        INNER JOIN colecoes_catalogo AS c
            ON c.id = ic.colecao_catalogo_id

        WHERE i.app_id = :app_id
          AND i.fonte_origem = :fonte
          AND i.skin_id_origem IN :skin_ids
          AND c.fonte = :fonte

        ORDER BY
            skin_id ASC,
            colecao_catalogo_id ASC

        FOR UPDATE
        """
    ).bindparams(
        bindparam(
            "skin_ids",
            expanding=True,
        )
    )

    resultado = conexao.execute(
        consulta,
        {
            "app_id": app_id,
            "fonte": "csgo_api",
            "skin_ids": tuple(sorted(ids_normalizados)),
        },
    )

    mapa: dict[str, set[int]] = {}

    for registro in resultado.mappings():
        skin_id = registro["skin_id"]
        colecao_id = registro["colecao_catalogo_id"]

        if skin_id not in ids_normalizados:
            raise RuntimeError(
                "A consulta retornou um skin_id não solicitado."
            )

        if (
            not isinstance(colecao_id, int)
            or isinstance(colecao_id, bool)
            or colecao_id <= 0
        ):
            raise RuntimeError(
                "ID de coleção inválido encontrado "
                f"para a skin {skin_id}."
            )

        mapa.setdefault(
            skin_id,
            set(),
        ).add(colecao_id)

    return {
        skin_id: sorted(ids)
        for skin_id, ids in sorted(mapa.items())
    }