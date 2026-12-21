from unittest.mock import Mock

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.pool import NullPool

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
            # A chave única modela o contrato lógico esperado pelo upsert de conteúdos.
            conexao.execute(text("""
                CREATE TABLE conteudos_conteineres_catalogo (
                    id INTEGER PRIMARY KEY,
                    conteiner_catalogo_id INTEGER NOT NULL,
                    fonte TEXT NOT NULL,
                    id_externo_conteudo TEXT NOT NULL,
                    nome_conteudo TEXT NOT NULL,
                    tipo_conteudo TEXT NOT NULL,
                    raridade TEXT,
                    indice_pintura INTEGER,
                    nome_fase TEXT,
                    url_imagem TEXT,
                    criado_em TEXT,
                    atualizado_em TEXT,
                    UNIQUE (conteiner_catalogo_id, fonte, id_externo_conteudo, tipo_conteudo)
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

@pytest.fixture
def persistencia_conteudo_sqlite(monkeypatch):
    """Simula o upsert do conteúdo segundo a identidade lógica esperada."""

    def persistir(conexao, **parametros):
        consulta = text("""
            INSERT INTO conteudos_conteineres_catalogo (
                conteiner_catalogo_id, fonte, id_externo_conteudo, nome_conteudo,
                tipo_conteudo, raridade, indice_pintura, nome_fase, url_imagem
            )
            VALUES (
                :conteiner_catalogo_id, :fonte, :id_externo_conteudo, :nome_conteudo,
                :tipo_conteudo, :raridade, :indice_pintura, :nome_fase, :url_imagem
            )
            ON CONFLICT (conteiner_catalogo_id, fonte, id_externo_conteudo, tipo_conteudo)
            DO UPDATE SET
                nome_conteudo = excluded.nome_conteudo,
                raridade = COALESCE(excluded.raridade, raridade),
                indice_pintura = COALESCE(excluded.indice_pintura, indice_pintura),
                nome_fase = COALESCE(excluded.nome_fase, nome_fase),
                url_imagem = COALESCE(excluded.url_imagem, url_imagem)
            RETURNING id
        """)
        return conexao.execute(consulta, parametros).scalar_one()

    persistencia = Mock(side_effect=persistir)
    monkeypatch.setattr(
        "skinexa.services.catalogo.conteudos.inserir_ou_atualizar_conteudo_conteiner_catalogo",
        persistencia,
    )
    return persistencia