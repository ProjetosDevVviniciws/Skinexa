from unittest.mock import Mock, patch

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.pool import NullPool

from skinexa.database.queries.conteineres_catalogo import (
    contar_conteineres_catalogo,
    obter_conteiner_catalogo_por_id_externo,
)

from skinexa.dto.catalogo.conteineres import (
    ConteinerCatalogoDTO,
)

from skinexa.services.catalogo.conteineres import (
    persistir_conteiner_catalogo,
    persistir_conteiner_csgo_api_com_item_catalogo,
)

def criar_conteiner_catalogo_dto(
    *,
    fonte: str = "csgo_api",
    id_externo: str = "crate-4001",
    nome: str = "CS:GO Weapon Case",
    item_catalogo_id: int | None = None,
    tipo_conteiner: str | None = None,
    url_imagem: str | None = None,
) -> ConteinerCatalogoDTO:
    """Cria um contêiner simulado para os testes."""

    return ConteinerCatalogoDTO(
        fonte=fonte,
        id_externo=id_externo,
        nome=nome,
        item_catalogo_id=item_catalogo_id,
        tipo_conteiner=tipo_conteiner,
        url_imagem=url_imagem,
    )

@patch(
    "skinexa.services.catalogo.conteineres."
    "inserir_ou_atualizar_conteiner_catalogo"
)

def test_persistir_conteiner_catalogo(
    mock_inserir,
):
    """Persiste um contêiner e retorna seu ID interno."""

    conexao = Mock()
    conteiner = criar_conteiner_catalogo_dto()

    mock_inserir.return_value = 10

    resultado = persistir_conteiner_catalogo(
        conexao,
        conteiner,
    )

    assert resultado == 10

    mock_inserir.assert_called_once_with(
        conexao,
        fonte="csgo_api",
        id_externo="crate-4001",
        nome="CS:GO Weapon Case",
        item_catalogo_id=None,
        tipo_conteiner=None,
        url_imagem=None,
    )

@patch(
    "skinexa.services.catalogo.conteineres."
    "inserir_ou_atualizar_conteiner_catalogo"
)

def test_persistir_conteiner_com_opcionais(
    mock_inserir,
):
    """Encaminha os campos opcionais corretamente."""

    conexao = Mock()

    conteiner = criar_conteiner_catalogo_dto(
        item_catalogo_id=100,
        tipo_conteiner="Case",
        url_imagem="https://exemplo.com/caixa.png",
    )

    mock_inserir.return_value = 20

    resultado = persistir_conteiner_catalogo(
        conexao,
        conteiner,
    )

    assert resultado == 20

    mock_inserir.assert_called_once_with(
        conexao,
        fonte="csgo_api",
        id_externo="crate-4001",
        nome="CS:GO Weapon Case",
        item_catalogo_id=100,
        tipo_conteiner="Case",
        url_imagem="https://exemplo.com/caixa.png",
    )

@patch(
    "skinexa.services.catalogo.conteineres."
    "inserir_ou_atualizar_conteiner_catalogo"
)

def test_persistir_conteiner_retorna_id_existente(
    mock_inserir,
):
    """Repassa o ID retornado pela query em chamadas repetidas."""

    conexao = Mock()
    conteiner = criar_conteiner_catalogo_dto()

    mock_inserir.return_value = 10

    primeiro_id = persistir_conteiner_catalogo(
        conexao,
        conteiner,
    )

    segundo_id = persistir_conteiner_catalogo(
        conexao,
        conteiner,
    )

    assert primeiro_id == segundo_id == 10
    assert mock_inserir.call_count == 2

@patch(
    "skinexa.services.catalogo.conteineres."
    "inserir_ou_atualizar_conteiner_catalogo"
)

def test_persistir_conteiner_propaga_erro_query(
    mock_inserir,
):
    """Propaga falhas da query para o chamador."""

    conexao = Mock()
    conteiner = criar_conteiner_catalogo_dto()

    mock_inserir.side_effect = RuntimeError(
        "Falha ao persistir contêiner."
    )

    with pytest.raises(
        RuntimeError,
        match="Falha ao persistir contêiner",
    ):
        persistir_conteiner_catalogo(
            conexao,
            conteiner,
        )

    mock_inserir.assert_called_once()

@patch(
    "skinexa.services.catalogo.conteineres."
    "inserir_ou_atualizar_conteiner_catalogo"
)

def test_persistir_conteiner_nao_gerencia_transacao(
    mock_inserir,
):
    """Não abre, confirma ou reverte transações."""

    conexao = Mock()
    conteiner = criar_conteiner_catalogo_dto()

    mock_inserir.return_value = 10

    persistir_conteiner_catalogo(
        conexao,
        conteiner,
    )

    conexao.begin.assert_not_called()
    conexao.commit.assert_not_called()
    conexao.rollback.assert_not_called()

    mock_inserir.assert_called_once()

@pytest.fixture
def engine_catalogo_conteineres(tmp_path):
    """Cria um catálogo SQLite isolado acessível em conexões independentes."""

    engine = create_engine(
        URL.create("sqlite+pysqlite", database=str(tmp_path / "conteineres.sqlite")),
        poolclass=NullPool,
    )
    try:
        with engine.begin() as conexao:
            conexao.execute(text("""
                CREATE TABLE itens_catalogo (
                    id INTEGER PRIMARY KEY,
                    app_id INTEGER NOT NULL,
                    tipo_item TEXT NOT NULL,
                    nome_mercado TEXT NOT NULL
                )
            """))
            conexao.execute(text("""
                CREATE TABLE variantes_itens_catalogo (
                    fonte TEXT NOT NULL,
                    id_externo TEXT NOT NULL,
                    item_catalogo_id INTEGER NOT NULL
                )
            """))
            conexao.execute(text("""
                CREATE TABLE conteineres_catalogo (
                    id INTEGER PRIMARY KEY,
                    fonte TEXT NOT NULL,
                    id_externo TEXT NOT NULL,
                    item_catalogo_id INTEGER,
                    nome TEXT NOT NULL,
                    tipo_conteiner TEXT,
                    url_imagem TEXT,
                    criado_em TEXT,
                    atualizado_em TEXT,
                    UNIQUE (fonte, id_externo)
                )
            """))
            conexao.execute(text("""
                INSERT INTO itens_catalogo (id, app_id, tipo_item, nome_mercado)
                VALUES
                    (100, 730, 'caixa', 'CS:GO Weapon Case'),
                    (200, 730, 'caixa', 'Gift Package'),
                    (300, 440, 'caixa', 'Caixa de outro jogo'),
                    (400, 730, 'adesivo', 'Sticker | Teste')
            """))
        yield engine
    finally:
        engine.dispose()

@pytest.fixture
def conexao_catalogo_conteineres(engine_catalogo_conteineres):
    """Fornece uma conexão transacional aos testes que usam um único contexto."""

    with engine_catalogo_conteineres.begin() as conexao:
        yield conexao

@pytest.fixture
def persistencia_conteiner_sqlite(monkeypatch):
    """Substitui o upsert MySQL por uma gravação equivalente no SQLite."""

    def persistir(conexao, **parametros):
        consulta = text("""
            INSERT INTO conteineres_catalogo (
                fonte, id_externo, item_catalogo_id, nome, tipo_conteiner, url_imagem
            )
            VALUES (
                :fonte, :id_externo, :item_catalogo_id, :nome, :tipo_conteiner, :url_imagem
            )
            ON CONFLICT (fonte, id_externo) DO UPDATE SET
                item_catalogo_id = COALESCE(excluded.item_catalogo_id, item_catalogo_id),
                nome = excluded.nome,
                tipo_conteiner = COALESCE(excluded.tipo_conteiner, tipo_conteiner),
                url_imagem = COALESCE(excluded.url_imagem, url_imagem)
            RETURNING id
        """)
        return conexao.execute(consulta, parametros).scalar_one()

    persistencia = Mock(side_effect=persistir)
    monkeypatch.setattr(
        "skinexa.services.catalogo.conteineres.inserir_ou_atualizar_conteiner_catalogo",
        persistencia,
    )
    return persistencia

def inserir_variante(
    conexao, item_catalogo_id, *, fonte="csgo_api", id_externo="crate-4001",
):
    """Prepara uma variante no catálogo de teste."""

    conexao.execute(
        text("""
            INSERT INTO variantes_itens_catalogo (fonte, id_externo, item_catalogo_id)
            VALUES (:fonte, :id_externo, :item_catalogo_id)
        """),
        {"fonte": fonte, "id_externo": id_externo, "item_catalogo_id": item_catalogo_id},
    )

@pytest.mark.parametrize(
    "existe_sem_vinculo",
    [False, True]
)

def test_associacao_conteiner_resolve_variante_e_preserva_id(
    engine_catalogo_conteineres, persistencia_conteiner_sqlite, existe_sem_vinculo,
):
    """Associa o item pela variante e preserva o ID em outra transação."""

    conteiner = criar_conteiner_catalogo_dto()

    with engine_catalogo_conteineres.begin() as conexao:
        inserir_variante(conexao, 100)
        id_anterior = None
        if existe_sem_vinculo:
            id_anterior = persistir_conteiner_catalogo(conexao, conteiner)

        primeiro_id = persistir_conteiner_csgo_api_com_item_catalogo(conexao, conteiner)

        if existe_sem_vinculo:
            assert primeiro_id == id_anterior

    with engine_catalogo_conteineres.begin() as conexao:
        segundo_id = persistir_conteiner_csgo_api_com_item_catalogo(conexao, conteiner)
        assert persistencia_conteiner_sqlite.call_args.args[0] is conexao

    assert segundo_id == primeiro_id
    assert conteiner.item_catalogo_id is None

    with engine_catalogo_conteineres.begin() as leitura:
        gravado = obter_conteiner_catalogo_por_id_externo(
            leitura, fonte=conteiner.fonte, id_externo=conteiner.id_externo,
        )
        assert gravado["id"] == primeiro_id
        assert gravado["item_catalogo_id"] == 100
        assert contar_conteineres_catalogo(leitura) == 1

def test_associacao_conteiner_fica_visivel_apos_commit(
    engine_catalogo_conteineres, persistencia_conteiner_sqlite,
):
    """Expõe o vínculo a outra conexão somente após o commit do chamador."""

    conteiner = criar_conteiner_catalogo_dto()

    with engine_catalogo_conteineres.begin() as conexao:
        inserir_variante(conexao, 100)
        conteiner_id = persistir_conteiner_csgo_api_com_item_catalogo(conexao, conteiner)

        with engine_catalogo_conteineres.begin() as leitura:
            gravado = obter_conteiner_catalogo_por_id_externo(
                leitura, fonte=conteiner.fonte, id_externo=conteiner.id_externo,
            )
            assert gravado is None

    with engine_catalogo_conteineres.begin() as leitura:
        gravado = obter_conteiner_catalogo_por_id_externo(
            leitura, fonte=conteiner.fonte, id_externo=conteiner.id_externo,
        )
        assert gravado["id"] == conteiner_id
        assert gravado["item_catalogo_id"] == 100

def test_associacao_conteiner_reverte_vinculo_apos_persistencia(
    engine_catalogo_conteineres, persistencia_conteiner_sqlite,
):
    """Remove a gravação se o chamador falhar antes de confirmar a transação."""

    conteiner = criar_conteiner_catalogo_dto()

    with engine_catalogo_conteineres.begin() as conexao:
        inserir_variante(conexao, 100)

    with pytest.raises(RuntimeError, match="Falha após a persistência"):
        with engine_catalogo_conteineres.begin() as conexao:
            conteiner_id = persistir_conteiner_csgo_api_com_item_catalogo(conexao, conteiner)
            gravado = obter_conteiner_catalogo_por_id_externo(
                conexao, fonte=conteiner.fonte, id_externo=conteiner.id_externo,
            )
            assert gravado["id"] == conteiner_id
            assert gravado["item_catalogo_id"] == 100
            raise RuntimeError("Falha após a persistência.")

    with engine_catalogo_conteineres.begin() as leitura:
        gravado = obter_conteiner_catalogo_por_id_externo(
            leitura, fonte=conteiner.fonte, id_externo=conteiner.id_externo,
        )
        assert gravado is None

@pytest.mark.parametrize(
    "vinculo_anterior",
    [None, 100]
)

def test_associacao_conteiner_sem_variante_preserva_vinculo(
    conexao_catalogo_conteineres, persistencia_conteiner_sqlite, vinculo_anterior,
):
    """Preserva o vínculo sem recorrer ao nome ou a outra identidade externa."""

    conexao = conexao_catalogo_conteineres
    conteiner = criar_conteiner_catalogo_dto()
    inserir_variante(conexao, 100, id_externo="crate-4002")
    inserir_variante(conexao, 200, fonte="outra_fonte")

    if vinculo_anterior is not None:
        persistir_conteiner_catalogo(
            conexao, criar_conteiner_catalogo_dto(item_catalogo_id=vinculo_anterior),
        )

    conteiner_id = persistir_conteiner_csgo_api_com_item_catalogo(conexao, conteiner)

    assert persistencia_conteiner_sqlite.call_args.kwargs["item_catalogo_id"] is None
    gravado = obter_conteiner_catalogo_por_id_externo(
        conexao, fonte=conteiner.fonte, id_externo=conteiner.id_externo,
    )
    assert gravado["id"] == conteiner_id
    assert gravado["item_catalogo_id"] == vinculo_anterior

def test_associacao_conteiner_rejeita_conflito_antes_de_gravar(
    conexao_catalogo_conteineres, persistencia_conteiner_sqlite,
):
    """Mantém o vínculo e os metadados quando a variante aponta para outro item."""

    conexao = conexao_catalogo_conteineres
    existente = criar_conteiner_catalogo_dto(item_catalogo_id=100)
    persistir_conteiner_catalogo(conexao, existente)
    persistencia_conteiner_sqlite.reset_mock()
    inserir_variante(conexao, 200)
    atualizado = criar_conteiner_catalogo_dto(nome="Nome alterado")

    with pytest.raises(RuntimeError, match="vinculado a outro item"):
        persistir_conteiner_csgo_api_com_item_catalogo(conexao, atualizado)

    persistencia_conteiner_sqlite.assert_not_called()
    gravado = obter_conteiner_catalogo_por_id_externo(
        conexao, fonte=existente.fonte, id_externo=existente.id_externo,
    )
    assert gravado["item_catalogo_id"] == 100
    assert gravado["nome"] == existente.nome

@pytest.mark.parametrize(
    "itens, mensagem",
    [
        ([100, 200], "Identidade externa da variante duplicada"),
        ([999], "não tem item comercial cadastrado"),
        ([300], "deve ser uma caixa do CS2"),
        ([400], "deve ser uma caixa do CS2"),
    ],
)

def test_associacao_conteiner_rejeita_variante_invalida_antes_de_gravar(
    conexao_catalogo_conteineres, persistencia_conteiner_sqlite, itens, mensagem,
):
    """Rejeita variantes duplicadas, órfãs ou ligadas a itens incompatíveis."""

    conexao = conexao_catalogo_conteineres
    conteiner = criar_conteiner_catalogo_dto()
    for item_catalogo_id in itens:
        inserir_variante(conexao, item_catalogo_id)

    with pytest.raises(RuntimeError, match=mensagem):
        persistir_conteiner_csgo_api_com_item_catalogo(conexao, conteiner)

    persistencia_conteiner_sqlite.assert_not_called()

def test_associacao_conteiner_propaga_falha_da_persistencia(
    conexao_catalogo_conteineres, persistencia_conteiner_sqlite,
):
    """Entrega ao chamador a falha de gravação após resolver a variante."""

    conexao = conexao_catalogo_conteineres
    conteiner = criar_conteiner_catalogo_dto()
    inserir_variante(conexao, 100)
    erro = RuntimeError("Falha ao gravar o contêiner.")
    persistencia_conteiner_sqlite.side_effect = erro

    with pytest.raises(RuntimeError) as resultado:
        persistir_conteiner_csgo_api_com_item_catalogo(conexao, conteiner)

    assert resultado.value is erro

@pytest.mark.parametrize(
    "fonte, item_catalogo_id",
    [("outra_fonte", None), ("csgo_api", 100)],
)

def test_associacao_conteiner_exige_csgo_api_sem_item(fonte, item_catalogo_id):
    """Rejeita outra fonte ou um vínculo fornecido diretamente no DTO."""

    conexao = Mock()
    conteiner = criar_conteiner_catalogo_dto(fonte=fonte, item_catalogo_id=item_catalogo_id)

    with pytest.raises(ValueError) as erro:
        persistir_conteiner_csgo_api_com_item_catalogo(conexao, conteiner)

    assert conexao.mock_calls == []
    assert str(erro.value) == "O contêiner deve ser da CSGO-API e vir sem item comercial."