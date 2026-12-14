from unittest.mock import MagicMock, Mock, call

import pytest
from sqlalchemy import create_engine, text

from skinexa.dto.catalogo.colecoes import ColecaoCatalogoDTO
from skinexa.services.catalogo import importacao_colecoes

def test_preserva_erro_de_commit_e_erro_de_liberacao(monkeypatch):
    """Preserva a causa primária e a falha secundária em campos distintos."""
    
    engine = Mock()
    contexto = MagicMock()
    engine.begin.return_value = contexto
    falha_commit = RuntimeError("falha no commit")
    falha_liberacao = RuntimeError("falha na liberação")
    contexto.__enter__.return_value.commit.side_effect = falha_commit
    contexto.__exit__.side_effect = falha_liberacao
    monkeypatch.setattr(importacao_colecoes, "ler_estado_lote_colecoes", Mock())

    with pytest.raises(importacao_colecoes.ErroCommitLote) as capturado:
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional(
            engine, [], informar_estado=Mock()
        )

    assert capturado.value.__cause__ is falha_commit
    assert capturado.value.erro_liberacao is falha_liberacao
    assert contexto.__exit__.call_args.args[1] is capturado.value

def criar_colecao_preparada(id_externo: str):
    """Cria uma coleção normalizada com um skin_id próprio."""
    
    return (
        ColecaoCatalogoDTO(
            fonte="csgo_api",
            id_externo=id_externo,
            nome=f"Coleção {id_externo}",
        ),
        {f"skin-{id_externo}"},
    )

@pytest.fixture
def engine_transacional_teste():
    """Cria um banco SQLite isolado para testes transacionais."""
    
    engine = create_engine("sqlite+pysqlite:///:memory:")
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

@pytest.fixture
def mock_associar(monkeypatch):
    """Simula a persistência de uma coleção e seus relacionamentos."""
    
    associar = Mock()
    monkeypatch.setattr(
        importacao_colecoes, "associar_itens_colecao_catalogo", associar
    )
    return associar

def test_importar_lote_preparado_consolida_resultados_na_mesma_conexao(
    engine_transacional_teste, mock_associar,
):
    """Usa o lote na ordem recebida, com uma conexão e um resumo agregado."""
    
    colecoes = (
        criar_colecao_preparada("collection-a"),
        criar_colecao_preparada("collection-b"),
    )
    mock_associar.side_effect = [(10, 3, 0), (20, 2, 1)]

    resultado = (
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional(
            engine_transacional_teste, colecoes
        )
    )

    conexao = mock_associar.call_args_list[0].args[0]
    assert mock_associar.call_args_list == [
        call(conexao, colecao, skin_ids) for colecao, skin_ids in colecoes
    ]
    assert list(resultado.items()) == [
        ("colecoes_processadas", 2),
        ("relacionamentos_processados", 5),
        ("skin_ids_sem_correspondencia", 1),
    ]

def test_importar_lote_preparado_vazio(engine_transacional_teste, mock_associar):
    """Retorna contadores zerados para o lote vazio, sem associar coleções."""
    
    resultado = (
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional(
            engine_transacional_teste, []
        )
    )

    mock_associar.assert_not_called()
    assert resultado == {
        "colecoes_processadas": 0,
        "relacionamentos_processados": 0,
        "skin_ids_sem_correspondencia": 0,
    }

@pytest.mark.parametrize(
    "colecao_id", 
    [0, -1, None, True]
)

def test_importar_lote_preparado_rejeita_colecao_id_invalido(
    engine_transacional_teste, mock_associar, colecao_id,
):
    """Rejeita um ID interno de coleção inválido retornado pela associação."""
    
    mock_associar.return_value = (colecao_id, 3, 0)

    with pytest.raises(RuntimeError, match="ID interno de coleção inválido"):
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional(
            engine_transacional_teste, [criar_colecao_preparada("collection-a")]
        )

@pytest.mark.parametrize(
    "posicao", 
    [1, 2]
)

@pytest.mark.parametrize(
    "valor", 
    [-1, True, "2"]
)

def test_importar_lote_preparado_rejeita_quantidade_invalida(
    engine_transacional_teste, mock_associar, posicao, valor,
):
    """Rejeita valores negativos, booleanos e textos nos contadores."""
    
    retorno = [10, 3, 0]
    retorno[posicao] = valor
    mock_associar.return_value = tuple(retorno)

    with pytest.raises(RuntimeError, match="Quantidade inválida no resumo"):
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional(
            engine_transacional_teste, [criar_colecao_preparada("collection-a")]
        )

def test_importar_lotes_preparados_preserva_commit_e_reverte_lote_com_falha(
    engine_transacional_teste, mock_associar,
):
    """Uma falha interrompe e reverte o lote atual, preservando o anterior."""

    def simular_associacao(conexao, colecao, _skin_ids):
        assert conexao.in_transaction()
        registro = conexao.execute(
            text("INSERT INTO verificacao_transacional (nome) VALUES (:nome)"),
            {"nome": colecao.id_externo},
        )
        if colecao.id_externo == "collection-c":
            raise RuntimeError("Falha ao persistir coleção.")
        return registro.lastrowid, 2, 0

    mock_associar.side_effect = simular_associacao

    resultado = (
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional(
            engine_transacional_teste, [criar_colecao_preparada("collection-a")]
        )
    )
    assert resultado["colecoes_processadas"] == 1

    lote = [
        criar_colecao_preparada(id_externo)
        for id_externo in ("collection-b", "collection-c", "collection-d")
    ]
    with pytest.raises(RuntimeError, match="Falha ao persistir coleção"):
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional(
            engine_transacional_teste, lote
        )

    assert [item.args[1].id_externo for item in mock_associar.call_args_list] == [
        "collection-a", "collection-b", "collection-c"
    ]
    with engine_transacional_teste.connect() as conexao:
        nomes = conexao.execute(
            text("SELECT nome FROM verificacao_transacional ORDER BY id")
        ).scalars().all()
    assert nomes == ["collection-a"]

@pytest.mark.parametrize(
    "alteracao,resultado",
    [
        ("SELECT 1", "igual"),
        ("UPDATE colecoes_catalogo SET nome = 'Outro' WHERE id = 1", "diferente"),
        ("DELETE FROM itens_colecoes_catalogo WHERE item_catalogo_id = 11", "invalido"),
        ("INSERT INTO itens_colecoes_catalogo VALUES (11, 2, 'csgo_api')", "invalido"),
        ("INSERT INTO itens_colecoes_catalogo VALUES (12, 1, 'csgo_api')", "igual"),
    ],
)

def test_leitura_do_estado_confere_variantes_e_exclusividade(alteracao, resultado):
    """Compara metadados e vínculos sem rejeitar associações de outra skin."""
    
    from skinexa.services.catalogo.importacao_colecoes import ler_estado_lote_colecoes

    colecao, _ = criar_colecao_preparada("collection-a")
    lote = [(colecao, {"skin-a", "skin-sem-variante"})]
    engine = create_engine("sqlite+pysqlite:///:memory:")
    with engine.begin() as conexao:
        instrucoes = [
            """CREATE TABLE colecoes_catalogo (
                id INTEGER, fonte TEXT, id_externo TEXT, nome TEXT,
                tipo_colecao TEXT, url_imagem TEXT, criado_em TEXT, atualizado_em TEXT
            )""",
            """CREATE TABLE itens_catalogo (
                id INTEGER, app_id INTEGER, fonte_origem TEXT, skin_id_origem TEXT
            )""",
            """CREATE TABLE itens_colecoes_catalogo (
                item_catalogo_id INTEGER, colecao_catalogo_id INTEGER, fonte_relacao TEXT
            )""",
            """INSERT INTO colecoes_catalogo VALUES
                (1, 'csgo_api', 'collection-a', 'Coleção', 'preservado', NULL, NULL, NULL),
                (2, 'csgo_api', 'collection-b', 'Outra', NULL, NULL, NULL, NULL)""",
            """INSERT INTO itens_catalogo VALUES
                (10, 730, 'csgo_api', 'skin-a'), (11, 730, 'csgo_api', 'skin-a'),
                (12, 730, 'csgo_api', 'skin-b')""",
            """INSERT INTO itens_colecoes_catalogo VALUES
                (10, 1, 'csgo_api'), (11, 1, 'fonte-anterior')""",
        ]
        for instrucao in instrucoes:
            conexao.execute(text(instrucao))
        esperado = ler_estado_lote_colecoes(conexao, lote)
    assert esperado is not None
    assert esperado.vinculos == {(10, 1, "csgo_api"), (11, 1, "fonte-anterior")}
    assert esperado.colecoes["csgo_api", "collection-a"][4] == "preservado"

    with engine.begin() as conexao:
        conexao.execute(text(alteracao))
    with engine.connect() as conexao:
        encontrado = ler_estado_lote_colecoes(conexao, lote)
    engine.dispose()

    if resultado == "invalido":
        assert encontrado is None
    elif resultado == "igual":
        assert encontrado == esperado
    else:
        assert encontrado is not None and encontrado != esperado