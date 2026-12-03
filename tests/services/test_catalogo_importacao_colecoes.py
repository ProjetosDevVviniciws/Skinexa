from copy import deepcopy
from unittest.mock import Mock, call, patch

import pytest
from sqlalchemy import create_engine, text

from skinexa.dto.catalogo.colecoes import (
    ColecaoCatalogoDTO,
)

from skinexa.integrations.catalogo.normalizador_colecoes_csgo_api import (
    ErroNormalizacaoColecaoCSGOAPI,
)

from skinexa.services.catalogo.importacao_colecoes import (
    importar_colecao_csgo_api,
    importar_lote_colecoes_csgo_api,
    importar_lote_colecoes_csgo_api_transacional,
)

MODULO = "skinexa.services.catalogo.importacao_colecoes"

def criar_registro_colecao(
    *,
    conteudos: list | None = None,
) -> dict:
    """Cria um registro simulado de coleção da CSGO-API."""

    if conteudos is None:
        conteudos = [
            {"id": "skin-ak47"},
            {"id": "skin-awp"},
        ]

    return {
        "id": "collection-test",
        "name": "Test Collection",
        "image": "https://exemplo.com/colecao.png",
        "contains": conteudos,
    }

@pytest.fixture
def mock_associar():
    """Simula a persistência das associações."""

    with patch(
        f"{MODULO}.associar_itens_colecao_catalogo"
    ) as mock:
        mock.return_value = (10, 5, 0)
        yield mock

def test_importar_colecao_csgo_api(
    mock_associar,
):
    """Normaliza uma coleção e encaminha seus skin_ids."""

    conexao = Mock()
    registro = criar_registro_colecao()

    resultado = importar_colecao_csgo_api(
        conexao,
        registro,
    )

    assert resultado == (10, 5, 0)

    mock_associar.assert_called_once()

    argumentos = mock_associar.call_args.args

    assert argumentos[0] is conexao

    assert argumentos[1] == ColecaoCatalogoDTO(
        fonte="csgo_api",
        id_externo="collection-test",
        nome="Test Collection",
        tipo_colecao=None,
        url_imagem="https://exemplo.com/colecao.png",
    )

    assert argumentos[2] == {
        "skin-ak47",
        "skin-awp",
    }

def test_importar_colecao_retorna_resumo_associacoes(
    mock_associar,
):
    """Repassa o resumo produzido pelo service de associações."""

    conexao = Mock()
    registro = criar_registro_colecao()

    mock_associar.return_value = (25, 8, 2)

    resultado = importar_colecao_csgo_api(
        conexao,
        registro,
    )

    assert resultado == (25, 8, 2)

    mock_associar.assert_called_once()

def test_importar_colecao_remove_skin_ids_duplicados(
    mock_associar,
):
    """Encaminha cada skin_id uma única vez."""

    conexao = Mock()

    registro = criar_registro_colecao(
        conteudos=[
            {"id": "skin-ak47"},
            {"id": "skin-awp"},
            {"id": "skin-ak47"},
        ],
    )

    importar_colecao_csgo_api(
        conexao,
        registro,
    )

    skin_ids = mock_associar.call_args.args[2]

    assert skin_ids == {
        "skin-ak47",
        "skin-awp",
    }

def test_importar_colecao_normaliza_skin_ids(
    mock_associar,
):
    """Remove espaços dos identificadores externos."""

    conexao = Mock()

    registro = criar_registro_colecao(
        conteudos=[
            {"id": "  skin-ak47  "},
            {"id": " skin-awp "},
        ],
    )

    importar_colecao_csgo_api(
        conexao,
        registro,
    )

    skin_ids = mock_associar.call_args.args[2]

    assert skin_ids == {
        "skin-ak47",
        "skin-awp",
    }

def test_importar_colecao_sem_skins(
    mock_associar,
):
    """Permite encaminhar uma coleção com contains vazio."""

    conexao = Mock()

    registro = criar_registro_colecao(
        conteudos=[],
    )

    resultado = importar_colecao_csgo_api(
        conexao,
        registro,
    )

    assert resultado == (10, 5, 0)

    assert mock_associar.call_args.args[2] == set()

@pytest.mark.parametrize(
    "campo, valor",
    [
        ("id", ""),
        ("name", "   "),
    ],
)

def test_importar_colecao_rejeita_identidade_invalida(
    mock_associar,
    campo,
    valor,
):
    """Rejeita coleções inválidas antes da persistência."""

    conexao = Mock()
    registro = criar_registro_colecao()

    registro[campo] = valor

    with pytest.raises(
        ErroNormalizacaoColecaoCSGOAPI,
    ):
        importar_colecao_csgo_api(
            conexao,
            registro,
        )

    mock_associar.assert_not_called()

@pytest.mark.parametrize(
    "conteudos",
    [
        None,
        {},
        "skin-ak47",
    ],
)

def test_importar_colecao_rejeita_contains_invalido(
    mock_associar,
    conteudos,
):
    """Não inicia associações com contains inválido."""

    conexao = Mock()
    registro = criar_registro_colecao()

    registro["contains"] = conteudos

    with pytest.raises(
        ErroNormalizacaoColecaoCSGOAPI,
        match="Relacionamentos da coleção inválidos",
    ):
        importar_colecao_csgo_api(
            conexao,
            registro,
        )

    mock_associar.assert_not_called()

def test_importar_colecao_rejeita_contains_ausente(
    mock_associar,
):
    """Rejeita a ausência do campo contains."""

    conexao = Mock()
    registro = criar_registro_colecao()

    del registro["contains"]

    with pytest.raises(
        ErroNormalizacaoColecaoCSGOAPI,
        match="Relacionamentos da coleção inválidos",
    ):
        importar_colecao_csgo_api(
            conexao,
            registro,
        )

    mock_associar.assert_not_called()

@pytest.mark.parametrize(
    "conteudo",
    [
        None,
        {"id": ""},
    ],
)

def test_importar_colecao_rejeita_skin_invalida(
    mock_associar,
    conteudo,
):
    """Rejeita skins inválidas antes de persistir."""

    conexao = Mock()

    registro = criar_registro_colecao(
        conteudos=[conteudo],
    )

    with pytest.raises(
        ErroNormalizacaoColecaoCSGOAPI,
    ):
        importar_colecao_csgo_api(
            conexao,
            registro,
        )

    mock_associar.assert_not_called()

def test_importar_colecao_respeita_ordem_operacoes():
    """Normaliza, extrai IDs e somente depois associa."""

    conexao = Mock()
    registro = criar_registro_colecao()

    colecao = ColecaoCatalogoDTO(
        fonte="csgo_api",
        id_externo="collection-test",
        nome="Test Collection",
    )

    with (
        patch(
            f"{MODULO}.normalizar_colecao_csgo_api"
        ) as mock_normalizar,
        patch(
            f"{MODULO}.extrair_skin_ids_colecao_csgo_api"
        ) as mock_extrair,
        patch(
            f"{MODULO}.associar_itens_colecao_catalogo"
        ) as mock_associar,
    ):
        mock_normalizar.return_value = colecao
        mock_extrair.return_value = {"skin-ak47"}
        mock_associar.return_value = (10, 1, 0)

        ordem = Mock()

        ordem.attach_mock(
            mock_normalizar,
            "normalizar",
        )
        ordem.attach_mock(
            mock_extrair,
            "extrair",
        )
        ordem.attach_mock(
            mock_associar,
            "associar",
        )

        resultado = importar_colecao_csgo_api(
            conexao,
            registro,
        )

        assert resultado == (10, 1, 0)

        assert ordem.mock_calls == [
            call.normalizar(registro),
            call.extrair(registro),
            call.associar(
                conexao,
                colecao,
                {"skin-ak47"},
            ),
        ]

def test_importar_colecao_propaga_erro_persistencia(
    mock_associar,
):
    """Propaga erros do service de associações."""

    conexao = Mock()
    registro = criar_registro_colecao()

    mock_associar.side_effect = RuntimeError(
        "Falha ao persistir relacionamentos."
    )

    with pytest.raises(
        RuntimeError,
        match="Falha ao persistir relacionamentos",
    ):
        importar_colecao_csgo_api(
            conexao,
            registro,
        )

    mock_associar.assert_called_once()

def test_importar_colecao_preserva_registro_original(
    mock_associar,
):
    """Não modifica o registro recebido da CSGO-API."""

    conexao = Mock()
    registro = criar_registro_colecao()

    original = deepcopy(registro)

    importar_colecao_csgo_api(
        conexao,
        registro,
    )

    assert registro == original

def test_importar_colecao_nao_gerencia_transacao(
    mock_associar,
):
    """Não abre, confirma ou reverte transações."""

    conexao = Mock()
    registro = criar_registro_colecao()

    importar_colecao_csgo_api(
        conexao,
        registro,
    )

    conexao.begin.assert_not_called()
    conexao.commit.assert_not_called()
    conexao.rollback.assert_not_called()
    
def test_importar_lote_rejeita_skin_em_colecoes_diferentes():
    """Impede que uma skin pertença a duas coleções no lote."""

    conexao = Mock()

    registros = [
        {
            "id": "collection-a",
            "name": "Collection A",
            "contains": [
                {"id": "skin-ak47"},
            ],
        },
        {
            "id": "collection-b",
            "name": "Collection B",
            "contains": [
                {"id": "skin-ak47"},
            ],
        },
    ]

    with patch(
        f"{MODULO}.importar_colecao_csgo_api"
    ) as mock_importar:
        with pytest.raises(
            ValueError,
            match="Conflito de coleção para a skin",
        ):
            importar_lote_colecoes_csgo_api(
                conexao,
                registros,
            )

        mock_importar.assert_not_called()
        
def test_importar_lote_aceita_skins_em_colecoes_distintas():
    """Permite coleções diferentes com skins diferentes."""

    conexao = Mock()

    registros = [
        {
            "id": "collection-a",
            "name": "Collection A",
            "contains": [
                {"id": "skin-ak47"},
            ],
        },
        {
            "id": "collection-b",
            "name": "Collection B",
            "contains": [
                {"id": "skin-awp"},
            ],
        },
    ]

    with patch(
        f"{MODULO}.importar_colecao_csgo_api"
    ) as mock_importar:
        mock_importar.side_effect = [
            (10, 3, 0),
            (20, 2, 0),
        ]

        resultado = importar_lote_colecoes_csgo_api(
            conexao,
            registros,
        )

    assert resultado == {
        "colecoes_processadas": 2,
        "relacionamentos_processados": 5,
        "skin_ids_sem_correspondencia": 0,
    }

    assert mock_importar.call_count == 2
    
def test_importar_lote_colecoes_vazio():
    """Aceita um lote vazio sem iniciar persistências."""

    conexao = Mock()

    with patch(
        f"{MODULO}.importar_colecao_csgo_api"
    ) as mock_importar:
        resultado = importar_lote_colecoes_csgo_api(
            conexao,
            [],
        )

    assert resultado == {
        "colecoes_processadas": 0,
        "relacionamentos_processados": 0,
        "skin_ids_sem_correspondencia": 0,
    }

    mock_importar.assert_not_called()

@pytest.mark.parametrize(
    "registros",
    [
        None,
        {},
        "collection-test",
    ],
)

def test_importar_lote_rejeita_estrutura_invalida(
    registros,
):
    """Exige que o lote seja uma lista."""

    conexao = Mock()

    with patch(
        f"{MODULO}.importar_colecao_csgo_api"
    ) as mock_importar:
        with pytest.raises(
            ValueError,
            match="O lote de coleções deve ser uma lista",
        ):
            importar_lote_colecoes_csgo_api(
                conexao,
                registros,
            )

    mock_importar.assert_not_called()

def test_importar_lote_rejeita_colecao_duplicada():
    """Não permite duas coleções com a mesma identidade."""

    conexao = Mock()

    registros = [
        criar_registro_colecao(),
        criar_registro_colecao(),
    ]

    with patch(
        f"{MODULO}.importar_colecao_csgo_api"
    ) as mock_importar:
        with pytest.raises(
            ValueError,
            match="Coleção duplicada no lote",
        ):
            importar_lote_colecoes_csgo_api(
                conexao,
                registros,
            )

    mock_importar.assert_not_called()

def test_importar_lote_valida_todos_antes_de_persistir():
    """Rejeita um registro inválido no final do lote."""

    conexao = Mock()

    registros = [
        {
            "id": "collection-a",
            "name": "Collection A",
            "contains": [{"id": "skin-ak47"}],
        },
        {
            "id": "collection-b",
            "name": "",
            "contains": [{"id": "skin-awp"}],
        },
    ]

    with patch(
        f"{MODULO}.importar_colecao_csgo_api"
    ) as mock_importar:
        with pytest.raises(
            ErroNormalizacaoColecaoCSGOAPI,
        ):
            importar_lote_colecoes_csgo_api(
                conexao,
                registros,
            )

    mock_importar.assert_not_called()

def test_importar_lote_consolida_resultados():
    """Soma os resultados de todas as coleções."""

    conexao = Mock()

    registros = [
        {
            "id": "collection-a",
            "name": "Collection A",
            "contains": [{"id": "skin-ak47"}],
        },
        {
            "id": "collection-b",
            "name": "Collection B",
            "contains": [{"id": "skin-awp"}],
        },
        {
            "id": "collection-c",
            "name": "Collection C",
            "contains": [{"id": "skin-m4a1"}],
        },
    ]

    with patch(
        f"{MODULO}.importar_colecao_csgo_api"
    ) as mock_importar:
        mock_importar.side_effect = [
            (10, 3, 0),
            (20, 2, 1),
            (30, 4, 0),
        ]

        resultado = importar_lote_colecoes_csgo_api(
            conexao,
            registros,
        )

    assert resultado == {
        "colecoes_processadas": 3,
        "relacionamentos_processados": 9,
        "skin_ids_sem_correspondencia": 1,
    }

    assert mock_importar.call_count == 3

@pytest.mark.parametrize(
    "colecao_id",
    [
        0,
        -1,
        None,
        True,
    ],
)

def test_importar_lote_rejeita_colecao_id_invalido(
    colecao_id,
):
    """Rejeita identificadores internos inválidos."""

    conexao = Mock()
    registros = [criar_registro_colecao()]

    with patch(
        f"{MODULO}.importar_colecao_csgo_api"
    ) as mock_importar:
        mock_importar.return_value = (
            colecao_id,
            3,
            0,
        )

        with pytest.raises(
            RuntimeError,
            match="ID interno de coleção inválido",
        ):
            importar_lote_colecoes_csgo_api(
                conexao,
                registros,
            )

@pytest.mark.parametrize(
    "posicao",
    [1, 2],
)
@pytest.mark.parametrize(
    "valor",
    [-1, True, "2"],
)

def test_importar_lote_rejeita_quantidade_invalida(
    posicao,
    valor,
):
    """Rejeita contadores negativos ou não inteiros."""

    conexao = Mock()
    registros = [criar_registro_colecao()]

    retorno = [10, 3, 0]
    retorno[posicao] = valor

    with patch(
        f"{MODULO}.importar_colecao_csgo_api"
    ) as mock_importar:
        mock_importar.return_value = tuple(retorno)

        with pytest.raises(
            RuntimeError,
            match="Quantidade inválida no resumo",
        ):
            importar_lote_colecoes_csgo_api(
                conexao,
                registros,
            )

def test_importar_lote_propaga_falha_persistencia():
    """Propaga erros ocorridos durante a importação."""

    conexao = Mock()
    registros = [criar_registro_colecao()]

    with patch(
        f"{MODULO}.importar_colecao_csgo_api"
    ) as mock_importar:
        mock_importar.side_effect = RuntimeError(
            "Falha ao persistir coleção."
        )

        with pytest.raises(
            RuntimeError,
            match="Falha ao persistir coleção",
        ):
            importar_lote_colecoes_csgo_api(
                conexao,
                registros,
            )

def test_importar_lote_nao_gerencia_transacao():
    """Deixa o controle transacional para o chamador."""

    conexao = Mock()
    registros = [criar_registro_colecao()]

    with patch(
        f"{MODULO}.importar_colecao_csgo_api"
    ) as mock_importar:
        mock_importar.return_value = (10, 3, 0)

        importar_lote_colecoes_csgo_api(
            conexao,
            registros,
        )

    conexao.begin.assert_not_called()
    conexao.commit.assert_not_called()
    conexao.rollback.assert_not_called()
    
@pytest.fixture
def engine_transacional_teste():
    """Cria um banco SQLite isolado para testes transacionais."""

    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
    )

    try:
        with engine.begin() as conexao:
            conexao.execute(
                text(
                    """
                    CREATE TABLE verificacao_transacional (
                        id INTEGER PRIMARY KEY,
                        nome TEXT NOT NULL
                    )
                    """
                )
            )

        yield engine

    finally:
        engine.dispose()

def test_importar_lote_transacional_repassa_conexao_e_registros(
    engine_transacional_teste,
):
    """Encaminha a conexão transacional e preserva o resumo."""

    registros = [criar_registro_colecao()]

    resumo_esperado = {
        "colecoes_processadas": 1,
        "relacionamentos_processados": 3,
        "skin_ids_sem_correspondencia": 0,
    }

    def simular_importacao(conexao, registros_recebidos):
        assert conexao.in_transaction()
        assert registros_recebidos is registros
        return resumo_esperado

    with patch(
        f"{MODULO}.importar_lote_colecoes_csgo_api",
        side_effect=simular_importacao,
    ) as mock_importar:
        resultado = (
            importar_lote_colecoes_csgo_api_transacional(
                engine_transacional_teste,
                registros,
            )
        )

    assert resultado == resumo_esperado
    mock_importar.assert_called_once()

def test_importar_lote_transacional_confirma_commit(
    engine_transacional_teste,
):
    """Confirma as alterações quando o lote termina sem erro."""

    registros = [criar_registro_colecao()]

    def simular_importacao(conexao, _registros):
        conexao.execute(
            text(
                """
                INSERT INTO verificacao_transacional (
                    id,
                    nome
                )
                VALUES (1, 'collection-a')
                """
            )
        )

        return {
            "colecoes_processadas": 1,
            "relacionamentos_processados": 0,
            "skin_ids_sem_correspondencia": 0,
        }

    with patch(
        f"{MODULO}.importar_lote_colecoes_csgo_api",
        side_effect=simular_importacao,
    ):
        importar_lote_colecoes_csgo_api_transacional(
            engine_transacional_teste,
            registros,
        )

    with engine_transacional_teste.connect() as conexao:
        nomes = conexao.execute(
            text(
                """
                SELECT nome
                FROM verificacao_transacional
                ORDER BY id
                """
            )
        ).scalars().all()

    assert nomes == ["collection-a"]

def test_importar_lote_transacional_executa_rollback(
    engine_transacional_teste,
):
    """Reverte alterações quando ocorre uma exceção."""

    registros = [criar_registro_colecao()]

    def simular_falha(conexao, _registros):
        conexao.execute(
            text(
                """
                INSERT INTO verificacao_transacional (
                    id,
                    nome
                )
                VALUES (1, 'collection-a')
                """
            )
        )

        raise RuntimeError(
            "Falha durante a importação do lote."
        )

    with patch(
        f"{MODULO}.importar_lote_colecoes_csgo_api",
        side_effect=simular_falha,
    ):
        with pytest.raises(
            RuntimeError,
            match="Falha durante a importação do lote",
        ):
            importar_lote_colecoes_csgo_api_transacional(
                engine_transacional_teste,
                registros,
            )

    with engine_transacional_teste.connect() as conexao:
        total = conexao.execute(
            text(
                """
                SELECT COUNT(*)
                FROM verificacao_transacional
                """
            )
        ).scalar_one()

    assert total == 0

def test_importar_lotes_transacoes_independentes(
    engine_transacional_teste,
):
    """Uma falha posterior não reverte um lote confirmado."""

    registros = [criar_registro_colecao()]

    def importar_primeiro_lote(conexao, _registros):
        conexao.execute(
            text(
                """
                INSERT INTO verificacao_transacional (
                    id,
                    nome
                )
                VALUES (1, 'collection-a')
                """
            )
        )

        return {
            "colecoes_processadas": 1,
            "relacionamentos_processados": 2,
            "skin_ids_sem_correspondencia": 0,
        }

    def importar_segundo_lote(conexao, _registros):
        conexao.execute(
            text(
                """
                INSERT INTO verificacao_transacional (
                    id,
                    nome
                )
                VALUES (2, 'collection-b')
                """
            )
        )

        raise RuntimeError(
            "Falha no segundo lote."
        )

    with patch(
        f"{MODULO}.importar_lote_colecoes_csgo_api",
        side_effect=importar_primeiro_lote,
    ):
        importar_lote_colecoes_csgo_api_transacional(
            engine_transacional_teste,
            registros,
        )

    with patch(
        f"{MODULO}.importar_lote_colecoes_csgo_api",
        side_effect=importar_segundo_lote,
    ):
        with pytest.raises(
            RuntimeError,
            match="Falha no segundo lote",
        ):
            importar_lote_colecoes_csgo_api_transacional(
                engine_transacional_teste,
                registros,
            )

    with engine_transacional_teste.connect() as conexao:
        nomes = conexao.execute(
            text(
                """
                SELECT nome
                FROM verificacao_transacional
                ORDER BY id
                """
            )
        ).scalars().all()

    assert nomes == ["collection-a"]

def test_importar_lote_transacional_encaminha_lote_vazio(
    engine_transacional_teste,
):
    """Delega o tratamento de lotes vazios ao service."""

    registros = []

    resumo_esperado = {
        "colecoes_processadas": 0,
        "relacionamentos_processados": 0,
        "skin_ids_sem_correspondencia": 0,
    }

    with patch(
        f"{MODULO}.importar_lote_colecoes_csgo_api",
        return_value=resumo_esperado,
    ) as mock_importar:
        resultado = (
            importar_lote_colecoes_csgo_api_transacional(
                engine_transacional_teste,
                registros,
            )
        )

    assert resultado == resumo_esperado

    mock_importar.assert_called_once()

    argumentos = mock_importar.call_args.args

    assert argumentos[1] is registros