from unittest.mock import Mock, call

import pytest
from sqlalchemy import create_engine, text

from skinexa.dto.catalogo.colecoes import ColecaoCatalogoDTO
from skinexa.services.catalogo import importacao_colecoes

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