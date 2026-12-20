from contextlib import nullcontext
from copy import deepcopy
from dataclasses import replace
from unittest.mock import Mock, call

import pytest
from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

from skinexa.dto.catalogo.conteineres import ConteinerCatalogoDTO
from skinexa.integrations.catalogo.normalizador_conteineres_csgo_api import (
    ErroNormalizacaoConteinerCSGOAPI,
)
from skinexa.services.catalogo import importacao_conteineres
from skinexa.services.catalogo.importacao_conteineres import (
    importar_lote_conteineres_preparados_csgo_api_transacional as importar_lote,
    preparar_lotes_conteineres_csgo_api as preparar_lotes,
)

def registros_caixas(quantidade):
    """Gera identidades cuja ordenação textual acompanha a numérica."""
    
    return [
        {"id": f"crate-{numero:03}", "name": f"Caixa {numero}"}
        for numero in range(quantidade)
    ]

@pytest.mark.parametrize(
    "quantidade, tamanhos", 
    [
        (0, []), (1, [1]), (100, [100]), (101, [100, 1])
    ]
)

def test_preparar_lotes_ordena_sem_alterar_entrada(quantidade, tamanhos, monkeypatch):
    """Prepara todos os registros uma vez, sem banco, e materializa lotes ordenados."""
    
    registros = list(reversed(registros_caixas(quantidade)))
    antes = deepcopy(registros)
    normalizar = Mock(wraps=importacao_conteineres.normalizar_conteiner_csgo_api)
    monkeypatch.setattr(
        importacao_conteineres, "normalizar_conteiner_csgo_api", normalizar
    )
    monkeypatch.setattr(
        Engine, "connect", Mock(side_effect=AssertionError("Acesso ao banco"))
    )

    lotes = preparar_lotes(registros)

    assert isinstance(lotes, list)
    assert all(isinstance(lote, tuple) for lote in lotes)
    assert [len(lote) for lote in lotes] == tamanhos
    assert [dto.id_externo for lote in lotes for dto in lote] == sorted(
        r["id"] for r in antes
    )
    assert normalizar.call_args_list == [call(r) for r in antes]
    assert registros == antes

@pytest.mark.parametrize(
    "ultimo, erro, mensagem",
    [
        ({"id": " crate-000 ", "name": "Caixa 0"}, ValueError, "Contêiner duplicado"),
        ({"id": "crate-100"}, ErroNormalizacaoConteinerCSGOAPI, "sem nome válido"),
    ],
)

def test_preparar_lotes_rejeita_erro_apos_limite(ultimo, erro, mensagem):
    """Uma falha no registro 101 impede que o primeiro lote seja devolvido."""
    
    with pytest.raises(erro, match=mensagem):
        preparar_lotes([*registros_caixas(100), ultimo])

def test_preparar_lotes_exige_lista():
    """Rejeita uma entrada global de consumo único antes de iterá-la."""
    
    with pytest.raises(TypeError, match="lista"):
        preparar_lotes(iter(registros_caixas(1)))

@pytest.mark.parametrize(
    "lote",
    [
        "",
        b"",
        bytearray(),
        memoryview(b""),
        {},
        iter([]),
        [ConteinerCatalogoDTO("csgo_api", "a", "A"), {}],
        [ConteinerCatalogoDTO("outra_fonte", "a", "A"), {}],
    ],
)

def test_importar_lote_rejeita_entrada_direta_invalida(lote):
    """Recusa formatos impróprios e elementos brutos antes de abrir a transação."""
    
    engine = Mock(spec=Engine)
    with pytest.raises(TypeError):
        importar_lote(engine, lote)
    engine.begin.assert_not_called()

@pytest.mark.parametrize(
    "fonte, item_catalogo_id", [("outra_fonte", None), ("csgo_api", 100)]
)

def test_importar_lote_rejeita_ultimo_dto_incompativel(
    fonte, item_catalogo_id, monkeypatch
):
    """Rejeita o lote antes de abrir conexão ou persistir o primeiro DTO válido."""
    
    primeiro, ultimo = preparar_lotes(registros_caixas(2))[0]
    ultimo = replace(ultimo, fonte=fonte, item_catalogo_id=item_catalogo_id)
    engine = Mock(spec=Engine)
    persistir = Mock()
    monkeypatch.setattr(
        importacao_conteineres,
        "persistir_conteiner_csgo_api_com_item_catalogo",
        persistir,
    )

    with pytest.raises(ValueError) as falha:
        importar_lote(engine, [primeiro, ultimo])

    assert (
        str(falha.value) == "O contêiner deve ser da CSGO-API e vir sem item comercial."
    )
    engine.begin.assert_not_called()
    engine.connect.assert_not_called()
    persistir.assert_not_called()

def test_importar_lote_respeita_limites_sem_transacao():
    """Devolve zero para lote vazio e rejeita 101 DTOs sem acessar o banco."""
    
    engine = Mock(spec=Engine)
    assert importar_lote(engine, ()) == {"conteineres_processados": 0}
    with pytest.raises(ValueError, match="no máximo 100"):
        importar_lote(engine, preparar_lotes(registros_caixas(1))[0] * 101)
    engine.begin.assert_not_called()

def test_importar_lote_verifica_tamanho_efetivamente_processado():
    """Recusa um lote que cresce entre a chamada e a leitura dos seus DTOs."""

    class LoteMutavel(list):
        def __iter__(self):
            self.append(self[-1])
            return super().__iter__()

    lote = LoteMutavel(preparar_lotes(registros_caixas(100))[0])
    engine = Mock(spec=Engine)
    assert len(lote) == 100
    with pytest.raises(ValueError, match="no máximo 100"):
        importar_lote(engine, lote)
    engine.begin.assert_not_called()

def test_importar_lote_preserva_ordem_e_conexao(monkeypatch):
    """Usa uma transação e entrega cada DTO ao serviço unitário na ordem recebida."""
    
    engine = Mock(spec=Engine)

    conexao = object()
    engine.begin.return_value = nullcontext(conexao)
    persistir = Mock()
    monkeypatch.setattr(
        importacao_conteineres,
        "persistir_conteiner_csgo_api_com_item_catalogo",
        persistir,
    )
    lote = list(reversed(preparar_lotes(registros_caixas(3))[0]))

    assert importar_lote(engine, lote) == {"conteineres_processados": 3}
    engine.begin.assert_called_once_with()
    assert persistir.call_args_list == [call(conexao, dto) for dto in lote]

def test_importar_lote_preserva_dtos_validados_se_lista_mudar_na_abertura(monkeypatch):
    """Persiste os mesmos objetos validados se a lista trocar um DTO por outro de igual valor."""
    
    originais = preparar_lotes(registros_caixas(2))[0]
    lote = list(originais)
    conexao = object()
    engine = Mock(spec=Engine)
    validar = Mock(
        wraps=importacao_conteineres.validar_conteiner_csgo_api_sem_item_catalogo
    )
    persistir = Mock()
    monkeypatch.setattr(
        importacao_conteineres, "validar_conteiner_csgo_api_sem_item_catalogo", validar
    )
    monkeypatch.setattr(
        importacao_conteineres,
        "persistir_conteiner_csgo_api_com_item_catalogo",
        persistir,
    )

    def abrir_transacao():
        for chamada, original in zip(validar.call_args_list, originais, strict=True):
            assert chamada.args[0] is original
        lote[-1] = replace(originais[-1])
        return nullcontext(conexao)

    engine.begin.side_effect = abrir_transacao
    assert importar_lote(engine, lote) == {"conteineres_processados": len(originais)}
    engine.begin.assert_called_once_with()
    assert lote[-1] is not originais[-1]
    for chamada, original in zip(persistir.call_args_list, originais, strict=True):
        assert chamada.args[0] is conexao
        assert chamada.args[1] is original

def test_importar_lote_propaga_falha_de_abertura(monkeypatch):
    """Uma falha ao obter a conexão interrompe o lote antes do primeiro registro."""
    
    engine = Mock(spec=Engine)
    erro = RuntimeError("Falha na abertura")
    engine.begin.side_effect = erro
    persistir = Mock()
    monkeypatch.setattr(
        importacao_conteineres,
        "persistir_conteiner_csgo_api_com_item_catalogo",
        persistir,
    )

    with pytest.raises(RuntimeError) as falha:
        importar_lote(engine, preparar_lotes(registros_caixas(1))[0])
    assert falha.value is erro
    engine.begin.assert_called_once_with()
    persistir.assert_not_called()

def test_importar_lote_propaga_falha_de_rollback(
    engine_catalogo_conteineres,
    monkeypatch,
):
    """Mantém o erro de processamento no contexto quando o rollback também falha."""
    
    engine = engine_catalogo_conteineres
    erro_processamento = RuntimeError("Falha no processamento")
    erro_rollback = RuntimeError("Falha no rollback")
    persistir = Mock(side_effect=erro_processamento)
    monkeypatch.setattr(
        importacao_conteineres,
        "persistir_conteiner_csgo_api_com_item_catalogo",
        persistir,
    )
    rollback_real = engine.dialect.do_rollback
    tentativas = []

    def falhar_primeiro_rollback(conexao):
        tentativas.append(conexao)
        if len(tentativas) == 1:
            raise erro_rollback
        rollback_real(conexao)

    monkeypatch.setattr(engine.dialect, "do_rollback", falhar_primeiro_rollback)
    with pytest.raises(RuntimeError) as falha:
        importar_lote(engine, preparar_lotes(registros_caixas(2))[0])

    assert falha.value is erro_rollback
    assert falha.value.__context__ is erro_processamento
    persistir.assert_called_once()

@pytest.mark.parametrize(
    "fase", 
    ["commit", "Connection.close()"]
)

def test_importar_lote_falha_apos_gravacao_efetivada(
    engine_catalogo_conteineres,
    persistencia_conteiner_sqlite,
    monkeypatch,
    fase,
):
    """Propaga o erro exposto pelo commit ou por Connection.close() após a gravação."""
    
    engine = engine_catalogo_conteineres
    erro = RuntimeError(f"Falha na fase de {fase}")
    if fase == "commit":
        alvo, metodo = engine.dialect, "do_commit"
    else:
        alvo, metodo = Connection, "close"
    original = getattr(alvo, metodo)

    def efetivar_e_falhar(conexao):
        original(conexao)
        raise erro

    with monkeypatch.context() as contexto:
        contexto.setattr(alvo, metodo, efetivar_e_falhar)
        with pytest.raises(RuntimeError) as falha:
            importar_lote(engine, preparar_lotes(registros_caixas(1))[0])

    assert falha.value is erro
    persistencia_conteiner_sqlite.assert_called_once()
    with engine.connect() as leitura:
        assert leitura.scalar(text("SELECT COUNT(*) FROM conteineres_catalogo")) == 1

def test_importar_lote_associa_e_preserva_id_na_reexecucao(
    engine_catalogo_conteineres,
    persistencia_conteiner_sqlite,
):
    """Importa a caixa com seu item e preserva o ID e o vínculo se a variante desaparecer."""
    
    engine = engine_catalogo_conteineres
    registros = registros_caixas(1)
    registros[0]["contains"] = [{"id": "skin-1", "name": "Skin"}]
    lote = preparar_lotes(registros)[0]
    with engine.begin() as conexao:
        conexao.execute(
            text(
                "INSERT INTO variantes_itens_catalogo VALUES ('csgo_api', 'crate-000', 100)"
            )
        )

    consulta = text("SELECT id, id_externo, item_catalogo_id FROM conteineres_catalogo")
    assert importar_lote(engine, lote) == {"conteineres_processados": 1}
    with engine.begin() as conexao:
        primeiro = conexao.execute(consulta).one()
        assert primeiro.id_externo == "crate-000"
        assert primeiro.item_catalogo_id == 100
        conexao.execute(
            text("DELETE FROM variantes_itens_catalogo WHERE id_externo = 'crate-000'")
        )

    assert importar_lote(engine, lote) == {"conteineres_processados": 1}
    with engine.connect() as leitura:
        assert leitura.execute(consulta).one() == primeiro

def test_importar_lote_reverte_somente_lote_com_conflito(
    engine_catalogo_conteineres,
    persistencia_conteiner_sqlite,
):
    """Um conflito após a primeira escrita do segundo lote preserva todo o primeiro."""
    
    engine = engine_catalogo_conteineres
    primeiro, segundo = preparar_lotes(registros_caixas(102))
    with engine.begin() as conexao:
        conexao.execute(
            text(
                "INSERT INTO variantes_itens_catalogo VALUES ('csgo_api', 'crate-101', 200)"
            )
        )
        conexao.execute(text("""
            INSERT INTO conteineres_catalogo (fonte, id_externo, nome, item_catalogo_id)
            VALUES ('csgo_api', 'crate-101', 'Nome anterior', 100)
        """))

    assert importar_lote(engine, primeiro) == {"conteineres_processados": 100}
    persistencia_conteiner_sqlite.reset_mock()
    with pytest.raises(RuntimeError, match="vinculado a outro item"):
        importar_lote(engine, segundo)

    persistencia_conteiner_sqlite.assert_called_once()
    assert persistencia_conteiner_sqlite.call_args.kwargs["id_externo"] == "crate-100"
    with engine.connect() as leitura:
        gravados = leitura.execute(text("""
            SELECT id_externo, nome, item_catalogo_id FROM conteineres_catalogo ORDER BY id_externo
        """)).all()
    assert gravados == [(dto.id_externo, dto.nome, None) for dto in primeiro] + [
        ("crate-101", "Nome anterior", 100)
    ]