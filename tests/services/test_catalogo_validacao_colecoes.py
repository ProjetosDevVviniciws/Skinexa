from copy import deepcopy

import pytest

from skinexa.integrations.catalogo.normalizador_colecoes_csgo_api import (
    ErroNormalizacaoColecaoCSGOAPI,
)

from skinexa.services.catalogo.validacao_colecoes import (
    validar_colecoes_csgo_api,
)

def criar_registro_colecao(
    *,
    id_externo: str = "collection-a",
    nome: str = "Collection A",
    skin_ids: list[str] | None = None,
) -> dict:
    """Cria um registro simulado de coleção da CSGO-API."""

    if skin_ids is None:
        skin_ids = [
            "skin-ak47",
            "skin-awp",
        ]

    return {
        "id": id_externo,
        "name": nome,
        "contains": [
            {"id": skin_id}
            for skin_id in skin_ids
        ],
    }

def test_validar_colecoes_aceita_colecao_valida():
    """Aceita uma coleção com identificadores válidos."""

    registros = [
        criar_registro_colecao(),
    ]

    resultado = validar_colecoes_csgo_api(
        registros
    )

    assert resultado is None

def test_validar_colecoes_aceita_multiplas_colecoes():
    """Aceita coleções diferentes com skins distintas."""

    registros = [
        criar_registro_colecao(
            id_externo="collection-a",
            nome="Collection A",
            skin_ids=["skin-ak47", "skin-awp"],
        ),
        criar_registro_colecao(
            id_externo="collection-b",
            nome="Collection B",
            skin_ids=["skin-m4a1"],
        ),
    ]

    resultado = validar_colecoes_csgo_api(
        registros
    )

    assert resultado is None

def test_validar_colecoes_aceita_lista_vazia():
    """Permite validar um conjunto vazio."""

    assert validar_colecoes_csgo_api([]) is None

def test_validar_colecoes_aceita_colecao_sem_skins():
    """Permite coleções com contains vazio."""

    registros = [
        criar_registro_colecao(
            skin_ids=[],
        ),
    ]

    assert validar_colecoes_csgo_api(registros) is None

def test_validar_colecoes_aceita_skin_repetida_na_mesma_colecao():
    """Não trata repetições internas como conflito entre coleções."""

    registros = [
        criar_registro_colecao(
            skin_ids=[
                "skin-ak47",
                "skin-ak47",
            ],
        ),
    ]

    assert validar_colecoes_csgo_api(registros) is None

def test_validar_colecoes_rejeita_skin_em_colecoes_diferentes():
    """Impede associar uma skin-base a duas coleções."""

    registros = [
        criar_registro_colecao(
            id_externo="collection-a",
            nome="Collection A",
            skin_ids=["skin-ak47"],
        ),
        criar_registro_colecao(
            id_externo="collection-b",
            nome="Collection B",
            skin_ids=["skin-ak47"],
        ),
    ]

    with pytest.raises(
        ValueError,
        match="Conflito de coleção para a skin",
    ):
        validar_colecoes_csgo_api(
            registros
        )

def test_validar_colecoes_detecta_conflito_em_posicoes_distantes():
    """Detecta conflitos mesmo entre registros distantes."""

    registros = [
        criar_registro_colecao(
            id_externo="collection-a",
            nome="Collection A",
            skin_ids=["skin-ak47"],
        ),
        criar_registro_colecao(
            id_externo="collection-b",
            nome="Collection B",
            skin_ids=["skin-awp"],
        ),
        criar_registro_colecao(
            id_externo="collection-c",
            nome="Collection C",
            skin_ids=["skin-m4a1"],
        ),
        criar_registro_colecao(
            id_externo="collection-d",
            nome="Collection D",
            skin_ids=["skin-ak47"],
        ),
    ]

    with pytest.raises(
        ValueError,
        match="Conflito de coleção para a skin skin-ak47",
    ):
        validar_colecoes_csgo_api(
            registros
        )

def test_validar_colecoes_rejeita_identidade_duplicada():
    """Rejeita coleções repetidas com a mesma identidade."""

    registros = [
        criar_registro_colecao(),
        criar_registro_colecao(),
    ]

    with pytest.raises(
        ValueError,
        match="Coleção duplicada no lote",
    ):
        validar_colecoes_csgo_api(
            registros
        )

def test_validar_colecoes_normaliza_identidades_duplicadas():
    """Detecta duplicações mesmo quando há espaços no ID."""

    registros = [
        criar_registro_colecao(
            id_externo="collection-a",
        ),
        criar_registro_colecao(
            id_externo="  collection-a  ",
        ),
    ]

    with pytest.raises(
        ValueError,
        match="Coleção duplicada no lote",
    ):
        validar_colecoes_csgo_api(
            registros
        )

def test_validar_colecoes_normaliza_skin_ids_antes_do_conflito():
    """Identifica conflitos após normalizar espaços dos skin_ids."""

    registros = [
        criar_registro_colecao(
            id_externo="collection-a",
            nome="Collection A",
            skin_ids=["skin-ak47"],
        ),
        criar_registro_colecao(
            id_externo="collection-b",
            nome="Collection B",
            skin_ids=["  skin-ak47  "],
        ),
    ]

    with pytest.raises(
        ValueError,
        match="Conflito de coleção para a skin",
    ):
        validar_colecoes_csgo_api(
            registros
        )

@pytest.mark.parametrize(
    "registros",
    [
        None,
        {},
        (),
        "collection-a",
        123,
    ],
)

def test_validar_colecoes_rejeita_lote_invalido(
    registros,
):
    """Exige uma lista de registros."""

    with pytest.raises(
        ValueError,
        match="O lote de coleções deve ser uma lista",
    ):
        validar_colecoes_csgo_api(
            registros
        )

@pytest.mark.parametrize(
    "registro",
    [
        None,
        [],
        "collection-a",
        123,
    ],
)

def test_validar_colecoes_rejeita_registro_invalido(
    registro,
):
    """Rejeita elementos que não representam coleções."""

    with pytest.raises(
        ErroNormalizacaoColecaoCSGOAPI,
    ):
        validar_colecoes_csgo_api(
            [registro]
        )

@pytest.mark.parametrize(
    "campo, valor",
    [
        ("id", ""),
        ("name", "   "),
    ],
)

def test_validar_colecoes_rejeita_identidade_invalida(
    campo,
    valor,
):
    """Rejeita coleções com identificação inválida."""

    registro = criar_registro_colecao()
    registro[campo] = valor

    with pytest.raises(
        ErroNormalizacaoColecaoCSGOAPI,
    ):
        validar_colecoes_csgo_api(
            [registro]
        )

@pytest.mark.parametrize(
    "conteudos",
    [
        None,
        {},
        "skin-ak47",
        123,
    ],
)

def test_validar_colecoes_rejeita_contains_invalido(
    conteudos,
):
    """Rejeita estruturas inválidas de relacionamentos."""

    registro = criar_registro_colecao()
    registro["contains"] = conteudos

    with pytest.raises(
        ErroNormalizacaoColecaoCSGOAPI,
        match="Relacionamentos da coleção inválidos",
    ):
        validar_colecoes_csgo_api(
            [registro]
        )

def test_validar_colecoes_rejeita_contains_ausente():
    """Rejeita coleção sem o campo contains."""

    registro = criar_registro_colecao()
    del registro["contains"]

    with pytest.raises(
        ErroNormalizacaoColecaoCSGOAPI,
        match="Relacionamentos da coleção inválidos",
    ):
        validar_colecoes_csgo_api(
            [registro]
        )

@pytest.mark.parametrize(
    "skin_id",
    [
        None,
        "",
        "   ",
        123,
    ],
)

def test_validar_colecoes_rejeita_skin_id_invalido(
    skin_id,
):
    """Rejeita skins com identificadores inválidos."""

    registro = criar_registro_colecao()
    registro["contains"] = [
        {"id": skin_id},
    ]

    with pytest.raises(
        ErroNormalizacaoColecaoCSGOAPI,
    ):
        validar_colecoes_csgo_api(
            [registro]
        )

def test_validar_colecoes_preserva_registros_originais():
    """Não modifica os dados recebidos da CSGO-API."""

    registros = [
        criar_registro_colecao(
            id_externo="collection-a",
            nome="Collection A",
            skin_ids=["  skin-ak47  "],
        ),
        criar_registro_colecao(
            id_externo="collection-b",
            nome="Collection B",
            skin_ids=["skin-awp"],
        ),
    ]

    original = deepcopy(registros)

    validar_colecoes_csgo_api(
        registros
    )

    assert registros == original

def test_validar_colecoes_nao_precisa_de_conexao():
    """Valida registros sem depender de conexão com o banco."""

    registros = [
        criar_registro_colecao(),
    ]

    assert validar_colecoes_csgo_api(
        registros
    ) is None