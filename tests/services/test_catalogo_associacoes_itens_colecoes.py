from unittest.mock import Mock, call, patch

import pytest

from skinexa.dto.catalogo.colecoes import (
    ColecaoCatalogoDTO,
    RelacaoItemColecaoDTO,
)

from skinexa.services.catalogo.associacoes_itens_colecoes import (
    associar_itens_colecao_catalogo,
)

MODULO = (
    "skinexa.services.catalogo."
    "associacoes_itens_colecoes"
)

@pytest.fixture
def colecao():
    """Cria uma coleção simulada da CSGO-API."""

    return ColecaoCatalogoDTO(
        fonte="csgo_api",
        id_externo="collection-test",
        nome="Test Collection",
    )

@pytest.fixture
def mocks_persistencia():
    """Simula bloqueios, consultas e persistência."""

    with (
        patch(
            f"{MODULO}.bloquear_itens_catalogo_por_skin_ids"
        ) as mock_bloquear_itens,
        patch(
            f"{MODULO}.obter_itens_catalogo_ids_por_skin_ids"
        ) as mock_obter_itens,
        patch(
            f"{MODULO}.obter_colecoes_catalogo_por_skin_ids"
        ) as mock_obter_colecoes,
        patch(
            f"{MODULO}.persistir_colecao_catalogo"
        ) as mock_persistir_colecao,
        patch(
            f"{MODULO}.persistir_relacao_item_colecao"
        ) as mock_persistir_relacao,
    ):
        mock_bloquear_itens.return_value = []
        mock_obter_itens.return_value = {}
        mock_obter_colecoes.return_value = {}
        mock_persistir_colecao.return_value = 10

        yield (
            mock_obter_itens,
            mock_persistir_colecao,
            mock_persistir_relacao,
        )

def test_associar_itens_colecao_catalogo(
    colecao,
    mocks_persistencia,
):
    """Associa todas as variantes comerciais de uma skin."""

    conexao = Mock()

    (
        mock_obter_itens,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-ak47": [100, 101, 102],
    }

    resultado = associar_itens_colecao_catalogo(
        conexao,
        colecao,
        {"skin-ak47"},
    )

    assert resultado == (10, 3, 0)

    mock_obter_itens.assert_called_once_with(
        conexao,
        {"skin-ak47"},
    )

    mock_persistir_colecao.assert_called_once_with(
        conexao,
        colecao,
    )

    assert mock_persistir_relacao.call_args_list == [
        call(
            conexao,
            RelacaoItemColecaoDTO(
                item_catalogo_id=100,
                colecao_catalogo_id=10,
                fonte_relacao="csgo_api",
            ),
        ),
        call(
            conexao,
            RelacaoItemColecaoDTO(
                item_catalogo_id=101,
                colecao_catalogo_id=10,
                fonte_relacao="csgo_api",
            ),
        ),
        call(
            conexao,
            RelacaoItemColecaoDTO(
                item_catalogo_id=102,
                colecao_catalogo_id=10,
                fonte_relacao="csgo_api",
            ),
        ),
    ]

def test_associar_multiplas_skins_colecao(
    colecao,
    mocks_persistencia,
):
    """Associa itens de diferentes skins à mesma coleção."""

    conexao = Mock()

    (
        mock_obter_itens,
        _,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-ak47": [100, 101],
        "skin-awp": [200, 201],
    }

    resultado = associar_itens_colecao_catalogo(
        conexao,
        colecao,
        {"skin-ak47", "skin-awp"},
    )

    assert resultado == (10, 4, 0)
    assert mock_persistir_relacao.call_count == 4

    ids_associados = {
        chamada.args[1].item_catalogo_id
        for chamada in mock_persistir_relacao.call_args_list
    }

    assert ids_associados == {
        100, 101, 200, 201,
    }

def test_associar_skin_sem_correspondencia(
    colecao,
    mocks_persistencia,
):
    """Contabiliza skins que não possuem itens comerciais."""

    conexao = Mock()

    (
        mock_obter_itens,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-ak47": [100, 101],
    }

    resultado = associar_itens_colecao_catalogo(
        conexao,
        colecao,
        {"skin-ak47", "skin-inexistente"},
    )

    assert resultado == (10, 2, 1)

    mock_persistir_colecao.assert_called_once()
    assert mock_persistir_relacao.call_count == 2

def test_associar_todas_skins_sem_correspondencia(
    colecao,
    mocks_persistencia,
):
    """Persiste a coleção mesmo sem itens correspondentes."""

    conexao = Mock()

    (
        mock_obter_itens,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {}

    resultado = associar_itens_colecao_catalogo(
        conexao,
        colecao,
        {"skin-inexistente"},
    )

    assert resultado == (10, 0, 1)

    mock_persistir_colecao.assert_called_once()
    mock_persistir_relacao.assert_not_called()

def test_associar_remove_ids_comerciais_duplicados(
    colecao,
    mocks_persistencia,
):
    """Evita processar o mesmo item duas vezes na coleção."""

    conexao = Mock()

    (
        mock_obter_itens,
        _,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-ak47": [100, 100, 101],
        "skin-awp": [101, 200],
    }

    resultado = associar_itens_colecao_catalogo(
        conexao,
        colecao,
        {"skin-ak47", "skin-awp"},
    )

    assert resultado == (10, 3, 0)

    ids_associados = [
        chamada.args[1].item_catalogo_id
        for chamada in mock_persistir_relacao.call_args_list
    ]

    assert ids_associados == [100, 101, 200]

def test_associar_normaliza_skin_ids(
    colecao,
    mocks_persistencia,
):
    """Remove espaços antes de consultar os identificadores."""

    conexao = Mock()

    (
        mock_obter_itens,
        _,
        _,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-ak47": [100],
    }

    resultado = associar_itens_colecao_catalogo(
        conexao,
        colecao,
        {"  skin-ak47  ", "skin-ak47"},
    )

    assert resultado == (10, 1, 0)

    mock_obter_itens.assert_called_once_with(
        conexao,
        {"skin-ak47"},
    )

def test_associar_conjunto_vazio(
    colecao,
    mocks_persistencia,
):
    """Permite persistir uma coleção sem skins informadas."""

    conexao = Mock()

    (
        mock_obter_itens,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    resultado = associar_itens_colecao_catalogo(
        conexao,
        colecao,
        set(),
    )

    assert resultado == (10, 0, 0)

    mock_obter_itens.assert_called_once_with(
        conexao,
        set(),
    )
    mock_persistir_colecao.assert_called_once()
    mock_persistir_relacao.assert_not_called()

@pytest.mark.parametrize(
    "skin_ids",
    [
        None,
        [],
        ("skin-ak47",),
        "skin-ak47",
    ],
)

def test_associar_rejeita_skin_ids_sem_set(
    colecao,
    mocks_persistencia,
    skin_ids,
):
    """Exige um conjunto de identificadores."""

    conexao = Mock()

    (
        mock_obter_itens,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    with pytest.raises(
        ValueError,
        match="Os skin_ids devem ser fornecidos como um conjunto",
    ):
        associar_itens_colecao_catalogo(
            conexao,
            colecao,
            skin_ids,
        )

    mock_obter_itens.assert_not_called()
    mock_persistir_colecao.assert_not_called()
    mock_persistir_relacao.assert_not_called()

@pytest.mark.parametrize(
    "skin_id",
    [
        "",
        "   ",
        123,
        None,
    ],
)

def test_associar_rejeita_skin_id_invalido(
    colecao,
    mocks_persistencia,
    skin_id,
):
    """Rejeita identificadores vazios ou não textuais."""

    conexao = Mock()

    (
        mock_obter_itens,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    with pytest.raises(ValueError):
        associar_itens_colecao_catalogo(
            conexao,
            colecao,
            {skin_id},
        )

    mock_obter_itens.assert_not_called()
    mock_persistir_colecao.assert_not_called()
    mock_persistir_relacao.assert_not_called()

def test_associar_rejeita_skin_id_nao_solicitado(
    colecao,
    mocks_persistencia,
):
    """Rejeita resultados de skins não solicitadas."""

    conexao = Mock()

    (
        mock_obter_itens,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-outra": [100],
    }

    with pytest.raises(
        RuntimeError,
        match="skin_id não solicitado",
    ):
        associar_itens_colecao_catalogo(
            conexao,
            colecao,
            {"skin-ak47"},
        )

    mock_persistir_colecao.assert_not_called()
    mock_persistir_relacao.assert_not_called()

@pytest.mark.parametrize(
    "item_id",
    [
        0,
        -1,
        None,
        True,
        "100",
    ],
)

def test_associar_rejeita_item_comercial_invalido(
    colecao,
    mocks_persistencia,
    item_id,
):
    """Rejeita IDs comerciais inválidos antes das gravações."""

    conexao = Mock()

    (
        mock_obter_itens,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-ak47": [item_id],
    }

    with pytest.raises(
        RuntimeError,
        match="IDs comerciais inválidos",
    ):
        associar_itens_colecao_catalogo(
            conexao,
            colecao,
            {"skin-ak47"},
        )

    mock_persistir_colecao.assert_not_called()
    mock_persistir_relacao.assert_not_called()

@pytest.mark.parametrize(
    "colecao_id",
    [
        0,
        -1,
        None,
    ],
)

def test_associar_rejeita_colecao_id_invalido(
    colecao,
    mocks_persistencia,
    colecao_id,
):
    """Não persiste relações com ID inválido de coleção."""

    conexao = Mock()

    (
        mock_obter_itens,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-ak47": [100],
    }

    mock_persistir_colecao.return_value = colecao_id

    with pytest.raises(
        RuntimeError,
        match="O ID interno da coleção é inválido",
    ):
        associar_itens_colecao_catalogo(
            conexao,
            colecao,
            {"skin-ak47"},
        )

    mock_persistir_relacao.assert_not_called()

def test_associar_propaga_erro_consulta(
    colecao,
    mocks_persistencia,
):
    """Propaga falha da consulta sem iniciar persistência."""

    conexao = Mock()

    (
        mock_obter_itens,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.side_effect = RuntimeError(
        "Falha ao consultar itens."
    )

    with pytest.raises(
        RuntimeError,
        match="Falha ao consultar itens",
    ):
        associar_itens_colecao_catalogo(
            conexao,
            colecao,
            {"skin-ak47"},
        )

    mock_persistir_colecao.assert_not_called()
    mock_persistir_relacao.assert_not_called()

def test_associar_propaga_erro_persistencia(
    colecao,
    mocks_persistencia,
):
    """Propaga falhas ao registrar relacionamentos."""

    conexao = Mock()

    (
        mock_obter_itens,
        _,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-ak47": [100],
    }

    mock_persistir_relacao.side_effect = RuntimeError(
        "Falha ao persistir relação."
    )

    with pytest.raises(
        RuntimeError,
        match="Falha ao persistir relação",
    ):
        associar_itens_colecao_catalogo(
            conexao,
            colecao,
            {"skin-ak47"},
        )

def test_associar_nao_gerencia_transacao(
    colecao,
    mocks_persistencia,
):
    """Mantém o gerenciamento transacional com o chamador."""

    conexao = Mock()

    (
        mock_obter_itens,
        _,
        _,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-ak47": [100],
    }

    associar_itens_colecao_catalogo(
        conexao,
        colecao,
        {"skin-ak47"},
    )

    conexao.begin.assert_not_called()
    conexao.commit.assert_not_called()
    conexao.rollback.assert_not_called()
    
def test_associar_permite_colecao_ja_vinculada(
    colecao,
    mocks_persistencia,
):
    """Permite reprocessar uma skin em sua coleção original."""

    conexao = Mock()

    (
        mock_obter_itens,
        _,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-ak47": [100, 101],
    }

    with patch(
        f"{MODULO}.obter_colecoes_catalogo_por_skin_ids",
        return_value={"skin-ak47": [10]},
    ):
        resultado = associar_itens_colecao_catalogo(
            conexao,
            colecao,
            {"skin-ak47"},
        )

    assert resultado == (10, 2, 0)
    assert mock_persistir_relacao.call_count == 2

def test_associar_rejeita_colecao_diferente_da_existente(
    colecao,
    mocks_persistencia,
):
    """Impede vincular uma skin a outra coleção."""

    conexao = Mock()

    (
        mock_obter_itens,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-ak47": [100, 101],
    }

    with patch(
        f"{MODULO}.obter_colecoes_catalogo_por_skin_ids",
        return_value={"skin-ak47": [20]},
    ):
        with pytest.raises(
            ValueError,
            match="Conflito de coleção para a skin",
        ):
            associar_itens_colecao_catalogo(
                conexao,
                colecao,
                {"skin-ak47"},
            )

    mock_persistir_colecao.assert_called_once()
    mock_persistir_relacao.assert_not_called()

def test_associar_rejeita_multiplas_colecoes_existentes(
    colecao,
    mocks_persistencia,
):
    """Detecta inconsistência nos vínculos já cadastrados."""

    conexao = Mock()

    (
        mock_obter_itens,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-ak47": [100],
    }

    with patch(
        f"{MODULO}.obter_colecoes_catalogo_por_skin_ids",
        return_value={"skin-ak47": [10, 20]},
    ):
        with pytest.raises(
            ValueError,
            match="Conflito de coleções já existente",
        ):
            associar_itens_colecao_catalogo(
                conexao,
                colecao,
                {"skin-ak47"},
            )

    mock_persistir_colecao.assert_not_called()
    mock_persistir_relacao.assert_not_called()

def test_associar_rejeita_skin_nao_solicitada_nos_vinculos(
    colecao,
    mocks_persistencia,
):
    """Rejeita resultados inesperados da consulta de vínculos."""

    conexao = Mock()

    (
        _,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    with patch(
        f"{MODULO}.obter_colecoes_catalogo_por_skin_ids",
        return_value={"skin-outra": [10]},
    ):
        with pytest.raises(
            RuntimeError,
            match="skin_id não solicitado",
        ):
            associar_itens_colecao_catalogo(
                conexao,
                colecao,
                {"skin-ak47"},
            )

    mock_persistir_colecao.assert_not_called()
    mock_persistir_relacao.assert_not_called()

@pytest.mark.parametrize(
    "colecao_id",
    [0, -1, None, True, "10"],
)

def test_associar_rejeita_id_de_colecao_existente_invalido(
    colecao,
    mocks_persistencia,
    colecao_id,
):
    """Rejeita IDs inválidos retornados pela consulta."""

    conexao = Mock()

    (
        _,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    with patch(
        f"{MODULO}.obter_colecoes_catalogo_por_skin_ids",
        return_value={"skin-ak47": [colecao_id]},
    ):
        with pytest.raises(
            RuntimeError,
            match="IDs de coleções inválidos",
        ):
            associar_itens_colecao_catalogo(
                conexao,
                colecao,
                {"skin-ak47"},
            )

    mock_persistir_colecao.assert_not_called()
    mock_persistir_relacao.assert_not_called()

def test_associar_propaga_erro_consulta_vinculos(
    colecao,
    mocks_persistencia,
):
    """Propaga falhas ao consultar associações existentes."""

    conexao = Mock()

    (
        _,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    with patch(
        f"{MODULO}.obter_colecoes_catalogo_por_skin_ids",
        side_effect=RuntimeError(
            "Falha ao consultar vínculos."
        ),
    ):
        with pytest.raises(
            RuntimeError,
            match="Falha ao consultar vínculos",
        ):
            associar_itens_colecao_catalogo(
                conexao,
                colecao,
                {"skin-ak47"},
            )

    mock_persistir_colecao.assert_not_called()
    mock_persistir_relacao.assert_not_called()
    
def test_associar_bloqueia_antes_de_consultar_e_persistir(
    colecao,
):
    """Garante a ordem bloqueio, consultas e persistência."""

    from unittest.mock import ANY, call

    conexao = Mock()

    with (
        patch(
            f"{MODULO}.bloquear_itens_catalogo_por_skin_ids"
        ) as mock_bloquear,
        patch(
            f"{MODULO}.obter_itens_catalogo_ids_por_skin_ids"
        ) as mock_obter_itens,
        patch(
            f"{MODULO}.obter_colecoes_catalogo_por_skin_ids"
        ) as mock_obter_colecoes,
        patch(
            f"{MODULO}.persistir_colecao_catalogo"
        ) as mock_persistir_colecao,
        patch(
            f"{MODULO}.persistir_relacao_item_colecao"
        ) as mock_persistir_relacao,
    ):
        mock_bloquear.return_value = [100]
        mock_obter_itens.return_value = {
            "skin-ak47": [100],
        }
        mock_obter_colecoes.return_value = {}
        mock_persistir_colecao.return_value = 10

        ordem = Mock()

        ordem.attach_mock(mock_bloquear, "bloquear")
        ordem.attach_mock(mock_obter_itens, "itens")
        ordem.attach_mock(mock_obter_colecoes, "colecoes")
        ordem.attach_mock(
            mock_persistir_colecao,
            "persistir_colecao",
        )
        ordem.attach_mock(
            mock_persistir_relacao,
            "persistir_relacao",
        )

        resultado = associar_itens_colecao_catalogo(
            conexao,
            colecao,
            {"skin-ak47"},
        )

        assert resultado == (10, 1, 0)

        assert ordem.mock_calls == [
            call.bloquear(
                conexao,
                {"skin-ak47"},
            ),
            call.itens(
                conexao,
                {"skin-ak47"},
            ),
            call.colecoes(
                conexao,
                {"skin-ak47"},
            ),
            call.persistir_colecao(
                conexao,
                colecao,
            ),
            call.persistir_relacao(
                conexao,
                ANY,
            ),
        ]

def test_associar_interrompe_se_bloqueio_falhar(
    colecao,
):
    """Não consulta nem persiste quando o bloqueio falha."""

    conexao = Mock()

    with (
        patch(
            f"{MODULO}.bloquear_itens_catalogo_por_skin_ids"
        ) as mock_bloquear,
        patch(
            f"{MODULO}.obter_itens_catalogo_ids_por_skin_ids"
        ) as mock_obter_itens,
        patch(
            f"{MODULO}.obter_colecoes_catalogo_por_skin_ids"
        ) as mock_obter_colecoes,
        patch(
            f"{MODULO}.persistir_colecao_catalogo"
        ) as mock_persistir_colecao,
        patch(
            f"{MODULO}.persistir_relacao_item_colecao"
        ) as mock_persistir_relacao,
    ):
        mock_bloquear.side_effect = RuntimeError(
            "Falha ao adquirir bloqueio."
        )

        with pytest.raises(
            RuntimeError,
            match="Falha ao adquirir bloqueio",
        ):
            associar_itens_colecao_catalogo(
                conexao,
                colecao,
                {"skin-ak47"},
            )

        mock_bloquear.assert_called_once_with(
            conexao,
            {"skin-ak47"},
        )

        mock_obter_itens.assert_not_called()
        mock_obter_colecoes.assert_not_called()
        mock_persistir_colecao.assert_not_called()
        mock_persistir_relacao.assert_not_called()

def test_associar_bloqueia_antes_de_detectar_conflito(
    colecao,
    mocks_persistencia,
):
    """Verifica que o conflito é analisado após o bloqueio."""

    conexao = Mock()

    (
        mock_obter_itens,
        mock_persistir_colecao,
        mock_persistir_relacao,
    ) = mocks_persistencia

    mock_obter_itens.return_value = {
        "skin-ak47": [100, 101],
    }

    with (
        patch(
            f"{MODULO}.bloquear_itens_catalogo_por_skin_ids",
            return_value=[100, 101],
        ) as mock_bloquear,
        patch(
            f"{MODULO}.obter_colecoes_catalogo_por_skin_ids",
            return_value={"skin-ak47": [10, 20]},
        ) as mock_obter_colecoes,
    ):
        with pytest.raises(
            ValueError,
            match="Conflito de coleções já existente",
        ):
            associar_itens_colecao_catalogo(
                conexao,
                colecao,
                {"skin-ak47"},
            )

        mock_bloquear.assert_called_once_with(
            conexao,
            {"skin-ak47"},
        )

        mock_obter_colecoes.assert_called_once_with(
            conexao,
            {"skin-ak47"},
        )

    mock_persistir_colecao.assert_not_called()
    mock_persistir_relacao.assert_not_called()

def test_associar_encaminha_skin_ids_normalizados_ao_bloqueio(
    colecao,
    mocks_persistencia,
):
    """O bloqueio utiliza identificadores sem espaços."""

    conexao = Mock()

    with patch(
        f"{MODULO}.bloquear_itens_catalogo_por_skin_ids",
        return_value=[],
    ) as mock_bloquear:
        associar_itens_colecao_catalogo(
            conexao,
            colecao,
            {
                "  skin-ak47  ",
                "skin-ak47",
                " skin-awp ",
            },
        )

        mock_bloquear.assert_called_once_with(
            conexao,
            {
                "skin-ak47",
                "skin-awp",
            },
        )

def test_associar_nao_gerencia_transacao_apos_bloqueio(
    colecao,
    mocks_persistencia,
):
    """Preserva o controle transacional no chamador."""

    conexao = Mock()

    with patch(
        f"{MODULO}.bloquear_itens_catalogo_por_skin_ids",
        return_value=[100],
    ) as mock_bloquear:
        associar_itens_colecao_catalogo(
            conexao,
            colecao,
            {"skin-ak47"},
        )

        mock_bloquear.assert_called_once()

    conexao.begin.assert_not_called()
    conexao.commit.assert_not_called()
    conexao.rollback.assert_not_called()