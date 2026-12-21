from contextlib import nullcontext
from copy import deepcopy
from dataclasses import replace
from unittest.mock import Mock, call

import pytest
from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

from skinexa.database.queries.conteudos_conteineres_catalogo import (
    listar_conteudos_por_conteiner_catalogo,
)
from skinexa.dto.catalogo.conteineres import (
    ConteinerCatalogoDTO,
    ConteinerComConteudosPreparadoDTO,
    ConteudoConteinerCatalogoDTO,
)
from skinexa.integrations.catalogo.normalizador_conteudos_csgo_api import (
    ErroNormalizacaoConteudoCSGOAPI,
)
from skinexa.integrations.catalogo.normalizador_conteineres_csgo_api import (
    ErroNormalizacaoConteinerCSGOAPI,
)
from skinexa.services.catalogo import importacao_conteineres
from skinexa.services.catalogo.importacao_conteineres import (
    importar_lote_conteineres_preparados_csgo_api_transacional as importar_lote,
    preparar_lotes_conteineres_csgo_api as preparar_lotes,
)

from skinexa.services.catalogo.importacao_conteineres import (
    importar_lote_conteineres_com_conteudos_preparados_csgo_api_transacional as importar_lote_integrado,
    preparar_lotes_conteineres_com_conteudos_csgo_api as preparar_lotes_integrados,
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

def registros_caixas_com_conteudos(quantidade):
    """Gera caixas com conteúdos comuns e raros reutilizados entre contêineres."""
    
    registros = registros_caixas(quantidade)
    for registro in registros:
        registro["contains"] = [
            {"id": "skin-z", "name": "Skin Z"},
            {"id": " skin-a ", "name": " Skin A "},
        ]
        registro["contains_rare"] = [{"id": "skin-a", "name": "Skin A rara"}]
    return registros

def criar_mocks_importacao_integrada(monkeypatch):
    """Isola a abertura da transação e os dois serviços de persistência."""
    
    engine = Mock(spec=Engine)
    persistir_conteiner = Mock(return_value=10)
    persistir_conteudo = Mock(return_value=20)
    monkeypatch.setattr(
        importacao_conteineres,
        "persistir_conteiner_csgo_api_com_item_catalogo",
        persistir_conteiner,
    )
    monkeypatch.setattr(
        importacao_conteineres,
        "persistir_conteudo_conteiner_catalogo",
        persistir_conteudo,
    )
    return engine, persistir_conteiner, persistir_conteudo

def verificar_sem_acesso_ao_banco(engine, persistir_conteiner, persistir_conteudo):
    """Confere que a validação impediu a abertura e ambas as gravações."""
    
    engine.begin.assert_not_called()
    engine.connect.assert_not_called()
    persistir_conteiner.assert_not_called()
    persistir_conteudo.assert_not_called()

@pytest.mark.parametrize(
    "quantidade, tamanhos", 
    [(0, []), (1, [1]), (100, [100]), (101, [100, 1])]
)

def test_preparar_lotes_integrados_ordena_agrupamentos_e_conteudos(
    quantidade, tamanhos, monkeypatch
):
    """Normaliza uma vez, preserva a entrada e mantém conteúdos junto do contêiner."""
    
    registros = list(reversed(registros_caixas_com_conteudos(quantidade)))
    antes = deepcopy(registros)
    normalizar_conteiner = Mock(
        wraps=importacao_conteineres.normalizar_conteiner_csgo_api
    )
    normalizar_conteudo = Mock(
        wraps=importacao_conteineres.normalizar_conteudo_csgo_api_sem_vinculo
    )
    monkeypatch.setattr(
        importacao_conteineres, "normalizar_conteiner_csgo_api", normalizar_conteiner
    )
    monkeypatch.setattr(
        importacao_conteineres,
        "normalizar_conteudo_csgo_api_sem_vinculo",
        normalizar_conteudo,
    )
    monkeypatch.setattr(
        Engine, "begin", Mock(side_effect=AssertionError("Acesso ao banco"))
    )
    monkeypatch.setattr(
        Engine, "connect", Mock(side_effect=AssertionError("Acesso ao banco"))
    )

    lotes = preparar_lotes_integrados(registros)

    assert isinstance(lotes, list)
    assert all(isinstance(lote, tuple) for lote in lotes)
    assert [len(lote) for lote in lotes] == tamanhos
    grupos = [grupo for lote in lotes for grupo in lote]
    assert [grupo.conteiner.id_externo for grupo in grupos] == sorted(
        registro["id"] for registro in antes
    )
    for grupo in grupos:
        assert isinstance(grupo, ConteinerComConteudosPreparadoDTO)
        assert isinstance(grupo.conteudos, tuple)
        assert [
            (conteudo.id_externo_conteudo, conteudo.tipo_conteudo)
            for conteudo in grupo.conteudos
        ] == [
            ("skin-a", "contains"),
            ("skin-a", "contains_rare"),
            ("skin-z", "contains"),
        ]
        assert grupo.conteudos[0].nome_conteudo == "Skin A"

    assert registros == antes
    assert normalizar_conteiner.call_args_list == [call(registro) for registro in antes]
    assert normalizar_conteudo.call_args_list == [
        call(conteudo, tipo_conteudo=tipo)
        for registro in antes
        for tipo in ("contains", "contains_rare")
        for conteudo in registro[tipo]
    ]

@pytest.mark.parametrize(
    "campos",
    [
        {},
        {"contains": None},
        {"contains_rare": None},
        {"contains": [], "contains_rare": []},
    ],
)

def test_preparar_lotes_integrados_aceita_ausencia_de_conteudos(campos):
    """Prepara o contêiner com tupla vazia quando nenhum conteúdo é informado."""
    
    registro = {**registros_caixas(1)[0], **campos}
    grupo = preparar_lotes_integrados([registro])[0][0]
    assert grupo.conteudos == ()

@pytest.mark.parametrize(
    "tipo", 
    ["contains", "contains_rare"]
)

@pytest.mark.parametrize(
    "valor", 
    ["", {}, (), 0, False]
)

def test_preparar_lotes_integrados_rejeita_campo_conteudos_invalido(tipo, valor):
    """Rejeita campos de conteúdo presentes com formato diferente de lista."""
    
    registro = {**registros_caixas(1)[0], tipo: valor}
    with pytest.raises(TypeError, match=tipo):
        preparar_lotes_integrados([registro])

@pytest.mark.parametrize(
    "alteracao, erro, mensagem",
    [
        ({"id": " crate-000 "}, ValueError, "Contêiner duplicado"),
        ({"name": ""}, ErroNormalizacaoConteinerCSGOAPI, "sem nome válido"),
        (
            {"contains_rare": [{"id": "skin-x"}]},
            ErroNormalizacaoConteudoCSGOAPI,
            "sem nome válido",
        ),
        (
            {
                "contains": [
                    {"id": "skin-x", "name": "X"},
                    {"id": " skin-x ", "name": "X"},
                ]
            },
            ValueError,
            "Conteúdo duplicado",
        ),
        (
            {
                "contains_rare": [
                    {"id": "skin-x", "name": "X"},
                    {"id": " skin-x ", "name": "Y"},
                ]
            },
            ValueError,
            "Conteúdo duplicado",
        ),
        (
            {"contains": [None]},
            ErroNormalizacaoConteudoCSGOAPI,
            "Registro de conteúdo inválido",
        ),
    ],
)

def test_preparar_lotes_integrados_rejeita_erro_no_registro_101(
    alteracao, erro, mensagem
):
    """Uma falha no último contêiner ou conteúdo impede a entrega do primeiro lote."""
    
    registros = registros_caixas_com_conteudos(101)
    registros[-1].update(alteracao)
    with pytest.raises(erro, match=mensagem):
        preparar_lotes_integrados(registros)

def test_preparar_lotes_integrados_exige_lista():
    """Recusa entrada consumível uma única vez antes de disponibilizar lotes."""
    
    with pytest.raises(TypeError, match="lista"):
        preparar_lotes_integrados(iter(registros_caixas_com_conteudos(1)))

@pytest.mark.parametrize(
    "lote", 
    ["", b"", bytearray(), memoryview(b""), {}, iter([])]
)

def test_importar_lote_integrado_rejeita_sequencia_invalida(lote, monkeypatch):
    """Recusa sequências incompatíveis sem abrir conexão ou persistir registros."""
    
    mocks = criar_mocks_importacao_integrada(monkeypatch)
    with pytest.raises(TypeError):
        importar_lote_integrado(mocks[0], lote)
    verificar_sem_acesso_ao_banco(*mocks)

@pytest.mark.parametrize(
    "campo, valor",
    [
        ("fonte", "outra_fonte"),
        ("fonte", None),
        ("item_catalogo_id", 100),
        ("id_externo", ""),
        ("id_externo", " id "),
        ("id_externo", "x" * 151),
        ("id_externo", 1),
        ("nome", None),
        ("nome", " "),
        ("nome", "x" * 256),
        ("tipo_conteiner", ""),
        ("tipo_conteiner", []),
        ("tipo_conteiner", "x" * 101),
        ("url_imagem", 123),
        ("url_imagem", " "),
    ],
)

def test_importar_lote_integrado_rejeita_ultimo_conteiner_incompativel(
    campo, valor, monkeypatch
):
    """Valida todos os campos do último contêiner antes de abrir a transação."""
    
    mocks = criar_mocks_importacao_integrada(monkeypatch)
    primeiro, ultimo = preparar_lotes_integrados(registros_caixas_com_conteudos(2))[0]
    ultimo = replace(ultimo, conteiner=replace(ultimo.conteiner, **{campo: valor}))

    with pytest.raises(ValueError):
        importar_lote_integrado(mocks[0], [primeiro, ultimo])
    verificar_sem_acesso_ao_banco(*mocks)

@pytest.mark.parametrize(
    "campo, valor",
    [
        ("fonte", "outra_fonte"),
        ("fonte", None),
        ("tipo_conteudo", "rare"),
        ("tipo_conteudo", []),
        ("id_externo_conteudo", ""),
        ("id_externo_conteudo", " skin "),
        ("id_externo_conteudo", "x" * 151),
        ("id_externo_conteudo", False),
        ("nome_conteudo", None),
        ("nome_conteudo", "x" * 256),
        ("raridade", ""),
        ("raridade", {}),
        ("raridade", "x" * 101),
        ("indice_pintura", True),
        ("indice_pintura", -1),
        ("indice_pintura", 4294967296),
        ("indice_pintura", "0"),
        ("indice_pintura", 1.0),
        ("nome_fase", " fase "),
        ("nome_fase", "x" * 101),
        ("nome_fase", []),
        ("url_imagem", 123),
        ("url_imagem", " "),
    ],
)

def test_importar_lote_integrado_rejeita_ultimo_conteudo_incompativel(
    campo, valor, monkeypatch
):
    """Valida até o último conteúdo do último agrupamento antes de qualquer gravação."""
    
    mocks = criar_mocks_importacao_integrada(monkeypatch)
    primeiro, ultimo = preparar_lotes_integrados(registros_caixas_com_conteudos(2))[0]
    alterado = replace(ultimo.conteudos[-1], **{campo: valor})
    ultimo = replace(ultimo, conteudos=(*ultimo.conteudos[:-1], alterado))

    with pytest.raises(ErroNormalizacaoConteudoCSGOAPI):
        importar_lote_integrado(mocks[0], [primeiro, ultimo])
    verificar_sem_acesso_ao_banco(*mocks)

@pytest.mark.parametrize(
    "estrutura", ["grupo", "conteiner", "lista", "conteudo", "dto_persistencia"]
)

def test_importar_lote_integrado_rejeita_estruturas_internas_invalidas(
    estrutura, monkeypatch
):
    """Rejeita agrupamentos e estruturas internas de tipos incompatíveis."""
    
    mocks = criar_mocks_importacao_integrada(monkeypatch)
    primeiro, ultimo = preparar_lotes_integrados(registros_caixas_com_conteudos(2))[0]
    invalidos = {
        "grupo": ultimo.conteiner,
        "conteiner": replace(ultimo, conteiner={}),
        "lista": replace(ultimo, conteudos=list(ultimo.conteudos)),
        "conteudo": replace(ultimo, conteudos=(*ultimo.conteudos, {})),
        "dto_persistencia": replace(
            ultimo,
            conteudos=(
                *ultimo.conteudos,
                ConteudoConteinerCatalogoDTO(10, "csgo_api", "skin-x", "X", "contains"),
            ),
        ),
    }

    with pytest.raises(TypeError):
        importar_lote_integrado(mocks[0], [primeiro, invalidos[estrutura]])
    verificar_sem_acesso_ao_banco(*mocks)

@pytest.mark.parametrize(
    "tipo", ["conteiner", "conteudo"]
)

def test_importar_lote_integrado_rejeita_identidades_duplicadas(tipo, monkeypatch):
    """Revalida a unicidade dentro de um lote fornecido diretamente."""
    
    mocks = criar_mocks_importacao_integrada(monkeypatch)
    primeiro, ultimo = preparar_lotes_integrados(registros_caixas_com_conteudos(2))[0]
    if tipo == "conteiner":
        ultimo = replace(ultimo, conteiner=primeiro.conteiner)
    else:
        ultimo = replace(ultimo, conteudos=(*ultimo.conteudos, ultimo.conteudos[0]))
    with pytest.raises(ValueError, match="duplicado"):
        importar_lote_integrado(mocks[0], [primeiro, ultimo])
    verificar_sem_acesso_ao_banco(*mocks)

def test_importar_lote_integrado_respeita_limites_sem_transacao(monkeypatch):
    """Retorna zero para lote vazio e recusa o lote que excede o limite efetivo."""
    
    mocks = criar_mocks_importacao_integrada(monkeypatch)
    engine = mocks[0]
    assert importar_lote_integrado(engine, ()) == {
        "conteineres_processados": 0,
        "conteudos_processados": 0,
    }

    class LoteMutavel(list):
        def __iter__(self):
            self.append(self[-1])
            return super().__iter__()

    lote = LoteMutavel(
        preparar_lotes_integrados(registros_caixas_com_conteudos(100))[0]
    )
    assert len(lote) == 100
    with pytest.raises(ValueError, match="no máximo 100"):
        importar_lote_integrado(engine, lote)
    verificar_sem_acesso_ao_banco(*mocks)

def test_importar_lote_integrado_preserva_identidade_ordem_e_conexao(monkeypatch):
    """Grava os mesmos DTOs preparados e a ordem recebida após a validação integral."""
    
    engine, persistir_conteiner, persistir_conteudo = criar_mocks_importacao_integrada(
        monkeypatch
    )
    originais = tuple(
        replace(grupo, conteudos=tuple(reversed(grupo.conteudos)))
        for grupo in reversed(
            preparar_lotes_integrados(registros_caixas_com_conteudos(2))[0]
        )
    )
    lote = list(originais)
    conexao = object()
    persistir_conteiner.side_effect = [200, 100]
    operacoes = Mock()
    operacoes.attach_mock(persistir_conteiner, "conteiner")
    operacoes.attach_mock(persistir_conteudo, "conteudo")
    validar_conteiner = Mock(
        wraps=importacao_conteineres.validar_campos_conteiner_csgo_api
    )
    validar_conteudo = Mock(
        wraps=importacao_conteineres.validar_conteudo_preparado_csgo_api
    )
    vincular = Mock(
        wraps=importacao_conteineres.vincular_conteudo_preparado_ao_conteiner
    )
    monkeypatch.setattr(
        importacao_conteineres, "validar_campos_conteiner_csgo_api", validar_conteiner
    )
    monkeypatch.setattr(
        importacao_conteineres, "validar_conteudo_preparado_csgo_api", validar_conteudo
    )
    monkeypatch.setattr(
        importacao_conteineres, "vincular_conteudo_preparado_ao_conteiner", vincular
    )
    conteudos = tuple(conteudo for grupo in originais for conteudo in grupo.conteudos)

    def abrir_transacao():
        assert validar_conteiner.call_count == len(originais)
        assert validar_conteudo.call_count == len(conteudos)
        for chamada, original in zip(
            validar_conteiner.call_args_list, originais, strict=True
        ):
            assert chamada.args[0] is original.conteiner
        for chamada, original in zip(
            validar_conteudo.call_args_list, conteudos, strict=True
        ):
            assert chamada.args[0] is original
        lote[-1] = replace(
            originais[-1],
            conteiner=replace(originais[-1].conteiner),
            conteudos=tuple(replace(conteudo) for conteudo in originais[-1].conteudos),
        )
        lote.reverse()
        return nullcontext(conexao)

    engine.begin.side_effect = abrir_transacao
    assert importar_lote_integrado(engine, lote) == {
        "conteineres_processados": 2,
        "conteudos_processados": 6,
    }
    engine.begin.assert_called_once_with()
    for chamada, original in zip(
        persistir_conteiner.call_args_list, originais, strict=True
    ):
        assert chamada.args[0] is conexao
        assert chamada.args[1] is original.conteiner
    for chamada, original in zip(vincular.call_args_list, conteudos, strict=True):
        assert chamada.args[0] is original
    assert [
        chamada.kwargs["conteiner_catalogo_id"] for chamada in vincular.call_args_list
    ] == [200, 200, 200, 100, 100, 100]
    assert [
        chamada.args[1].id_externo_conteudo
        for chamada in persistir_conteudo.call_args_list
    ] == [conteudo.id_externo_conteudo for conteudo in conteudos]
    assert [
        chamada.args[1].tipo_conteudo for chamada in persistir_conteudo.call_args_list
    ] == [conteudo.tipo_conteudo for conteudo in conteudos]
    assert all(
        chamada.args[0] is conexao for chamada in persistir_conteudo.call_args_list
    )
    assert [chamada[0] for chamada in operacoes.mock_calls] == [
        "conteiner",
        "conteudo",
        "conteudo",
        "conteudo",
        "conteiner",
        "conteudo",
        "conteudo",
        "conteudo",
    ]

def test_importar_lote_integrado_propaga_falha_de_abertura(monkeypatch):
    """Propaga a abertura malsucedida sem tentativa automática ou persistência."""
    
    engine, persistir_conteiner, persistir_conteudo = criar_mocks_importacao_integrada(
        monkeypatch
    )
    erro = RuntimeError("Falha na abertura")
    engine.begin.side_effect = erro
    with pytest.raises(RuntimeError) as falha:
        importar_lote_integrado(
            engine, preparar_lotes_integrados(registros_caixas_com_conteudos(1))[0]
        )
    assert falha.value is erro
    engine.begin.assert_called_once_with()
    persistir_conteiner.assert_not_called()
    persistir_conteudo.assert_not_called()

@pytest.mark.parametrize(
    "conteiner_id", 
    [None, 0, -1, True, "10"]
)

def test_importar_lote_integrado_rejeita_id_interno_invalido(conteiner_id, monkeypatch):
    """Rejeita o ID retornado durante a transação antes de persistir conteúdos."""
    
    engine, persistir_conteiner, persistir_conteudo = criar_mocks_importacao_integrada(
        monkeypatch
    )
    engine.begin.return_value = nullcontext(object())
    persistir_conteiner.return_value = conteiner_id
    with pytest.raises(
        ErroNormalizacaoConteudoCSGOAPI, match="ID do contêiner inválido"
    ):
        importar_lote_integrado(
            engine, preparar_lotes_integrados(registros_caixas_com_conteudos(1))[0]
        )
    engine.begin.assert_called_once_with()
    persistir_conteiner.assert_called_once()
    persistir_conteudo.assert_not_called()

def test_importar_lote_integrado_confirma_vinculos_em_uma_transacao(
    engine_catalogo_conteineres,
    persistencia_conteiner_sqlite,
    persistencia_conteudo_sqlite,
):
    """Confirma conteúdos comuns e raros sob seus contêineres após o commit do lote."""
    
    engine = engine_catalogo_conteineres
    lote = preparar_lotes_integrados(registros_caixas_com_conteudos(2))[0]
    with engine.begin() as conexao:
        conexao.execute(
            text(
                "INSERT INTO variantes_itens_catalogo VALUES ('csgo_api', 'crate-000', 100)"
            )
        )

    persistir_real = persistencia_conteudo_sqlite.side_effect

    def conferir_visibilidade(conexao, **parametros):
        conteudo_id = persistir_real(conexao, **parametros)
        with engine.connect() as leitura:
            assert (
                leitura.scalar(text("SELECT COUNT(*) FROM conteineres_catalogo")) == 0
            )
            assert (
                leitura.scalar(
                    text("SELECT COUNT(*) FROM conteudos_conteineres_catalogo")
                )
                == 0
            )
        return conteudo_id

    persistencia_conteudo_sqlite.side_effect = conferir_visibilidade
    assert importar_lote_integrado(engine, lote) == {
        "conteineres_processados": 2,
        "conteudos_processados": 6,
    }
    conexao = persistencia_conteiner_sqlite.call_args_list[0].args[0]
    assert all(
        chamada.args[0] is conexao
        for chamada in persistencia_conteiner_sqlite.call_args_list
    )
    assert all(
        chamada.args[0] is conexao
        for chamada in persistencia_conteudo_sqlite.call_args_list
    )

    with engine.connect() as leitura:
        gravados = leitura.execute(text("""
            SELECT c.id_externo, c.item_catalogo_id, cc.id_externo_conteudo, cc.tipo_conteudo
            FROM conteineres_catalogo c
            JOIN conteudos_conteineres_catalogo cc ON cc.conteiner_catalogo_id = c.id
            ORDER BY c.id_externo, cc.id_externo_conteudo, cc.tipo_conteudo
        """)).all()
        assert gravados == [
            (
                grupo.conteiner.id_externo,
                item_id,
                conteudo.id_externo_conteudo,
                conteudo.tipo_conteudo,
            )
            for grupo, item_id in zip(lote, (100, None), strict=True)
            for conteudo in grupo.conteudos
        ]
        assert leitura.scalar(
            text("SELECT COUNT(*) FROM conteudos_conteineres_catalogo")
        ) == len(gravados)

def test_importar_lote_integrado_reexecuta_preservando_ids_vinculos_e_metadados(
    engine_catalogo_conteineres,
    persistencia_conteiner_sqlite,
    persistencia_conteudo_sqlite,
):
    """Reexecuta o upsert aditivo e atualiza opcionais, inclusive o paint index zero."""
    
    engine = engine_catalogo_conteineres
    registro = {
        "id": "crate-000",
        "name": "Caixa original",
        "contains": [
            {
                "id": "skin-a",
                "name": "Original",
                "rarity": {"name": "Rare"},
                "paint_index": "11",
                "phase": "Phase 1",
                "image": "https://exemplo.com/a",
            }
        ],
        "contains_rare": [{"id": "skin-a", "name": "Raro"}],
    }
    with engine.begin() as conexao:
        conexao.execute(
            text(
                "INSERT INTO variantes_itens_catalogo VALUES ('csgo_api', 'crate-000', 100)"
            )
        )
    lote = preparar_lotes_integrados([registro])[0]
    assert importar_lote_integrado(engine, lote) == {
        "conteineres_processados": 1,
        "conteudos_processados": 2,
    }

    with engine.begin() as conexao:
        pai = conexao.execute(
            text("SELECT id, item_catalogo_id FROM conteineres_catalogo")
        ).one()
        iniciais = listar_conteudos_por_conteiner_catalogo(
            conexao, conteiner_catalogo_id=pai.id
        )
        conexao.execute(
            text("DELETE FROM variantes_itens_catalogo WHERE id_externo = 'crate-000'")
        )
    assert pai.item_catalogo_id == 100
    assert len(iniciais) == 2

    atualizado = {
        "id": "crate-000",
        "name": "Caixa atualizada",
        "contains": [{"id": "skin-a", "name": "Atualizado"}],
    }
    resumo = importar_lote_integrado(engine, preparar_lotes_integrados([atualizado])[0])
    assert resumo == {"conteineres_processados": 1, "conteudos_processados": 1}
    with engine.connect() as leitura:
        assert (
            leitura.execute(
                text("SELECT id, item_catalogo_id FROM conteineres_catalogo")
            ).one()
            == pai
        )
        preservados = listar_conteudos_por_conteiner_catalogo(
            leitura, conteiner_catalogo_id=pai.id
        )
    assert preservados == [{**iniciais[0], "nome_conteudo": "Atualizado"}, iniciais[1]]

    atualizado["contains"][0].update(
        {
            "rarity": {"name": "Novo"},
            "paint_index": 0,
            "phase": {"name": "Phase 2"},
            "image": "https://exemplo.com/b",
        }
    )
    lote_atualizado = preparar_lotes_integrados([atualizado])[0]
    for _ in range(2):
        assert importar_lote_integrado(engine, lote_atualizado) == resumo
    with engine.connect() as leitura:
        finais = listar_conteudos_por_conteiner_catalogo(
            leitura, conteiner_catalogo_id=pai.id
        )
        assert leitura.scalar(text("SELECT COUNT(*) FROM conteineres_catalogo")) == 1
    assert finais == [
        {
            **preservados[0],
            "raridade": "Novo",
            "indice_pintura": 0,
            "nome_fase": "Phase 2",
            "url_imagem": "https://exemplo.com/b",
        },
        iniciais[1],
    ]

    sem_conteudos = {**atualizado, "contains": None, "contains_rare": []}
    assert importar_lote_integrado(
        engine, preparar_lotes_integrados([sem_conteudos])[0]
    ) == {"conteineres_processados": 1, "conteudos_processados": 0}
    with engine.connect() as leitura:
        assert (
            listar_conteudos_por_conteiner_catalogo(
                leitura, conteiner_catalogo_id=pai.id
            )
            == finais
        )

def test_importar_lote_integrado_reverte_apenas_lote_com_falha_em_conteudo(
    engine_catalogo_conteineres,
    persistencia_conteiner_sqlite,
    persistencia_conteudo_sqlite,
):
    """Reverte inserções e atualizações do segundo lote e preserva o primeiro confirmado."""
    
    engine = engine_catalogo_conteineres
    primeiro, segundo = preparar_lotes_integrados(registros_caixas_com_conteudos(102))
    registro_existente = {
        "id": "crate-100",
        "name": "Caixa anterior",
        "contains": [{"id": "skin-a", "name": "Conteúdo anterior", "paint_index": 8}],
    }
    importar_lote_integrado(engine, preparar_lotes_integrados([registro_existente])[0])
    assert importar_lote_integrado(engine, primeiro) == {
        "conteineres_processados": 100,
        "conteudos_processados": 300,
    }
    consulta_pais = text("SELECT * FROM conteineres_catalogo ORDER BY id")
    consulta_filhos = text("SELECT * FROM conteudos_conteineres_catalogo ORDER BY id")
    with engine.connect() as leitura:
        pais_antes = leitura.execute(consulta_pais).all()
        filhos_antes = leitura.execute(consulta_filhos).all()

    persistencia_conteiner_sqlite.reset_mock()
    persistencia_conteudo_sqlite.reset_mock()
    persistir_real = persistencia_conteudo_sqlite.side_effect
    erro = RuntimeError("Falha após gravação do quarto conteúdo")

    def persistir_e_falhar(conexao, **parametros):
        conteudo_id = persistir_real(conexao, **parametros)
        if persistencia_conteudo_sqlite.call_count == 4:
            raise erro
        return conteudo_id

    persistencia_conteudo_sqlite.side_effect = persistir_e_falhar
    with pytest.raises(RuntimeError) as falha:
        importar_lote_integrado(engine, segundo)
    assert falha.value is erro
    assert persistencia_conteiner_sqlite.call_count == 2
    assert persistencia_conteudo_sqlite.call_count == 4

    with engine.connect() as leitura:
        assert leitura.execute(consulta_pais).all() == pais_antes
        assert leitura.execute(consulta_filhos).all() == filhos_antes
        assert len(pais_antes) == 101
        assert len(filhos_antes) == 301

def test_importar_lote_integrado_reverte_conteudos_quando_associacao_posterior_falha(
    engine_catalogo_conteineres,
    persistencia_conteiner_sqlite,
    persistencia_conteudo_sqlite,
):
    """Desfaz os conteúdos já escritos no lote se outro contêiner tiver vínculo conflitante."""
    
    engine = engine_catalogo_conteineres
    lote = preparar_lotes_integrados(registros_caixas_com_conteudos(2))[0]
    with engine.begin() as conexao:
        conexao.execute(
            text(
                "INSERT INTO variantes_itens_catalogo VALUES ('csgo_api', 'crate-001', 200)"
            )
        )
        conexao.execute(text("""
            INSERT INTO conteineres_catalogo (fonte, id_externo, nome, item_catalogo_id)
            VALUES ('csgo_api', 'crate-001', 'Caixa anterior', 100)
        """))

    with pytest.raises(RuntimeError, match="vinculado a outro item"):
        importar_lote_integrado(engine, lote)
    assert persistencia_conteudo_sqlite.call_count == 3
    with engine.connect() as leitura:
        assert leitura.execute(
            text("SELECT id_externo, nome, item_catalogo_id FROM conteineres_catalogo")
        ).all() == [("crate-001", "Caixa anterior", 100)]
        assert (
            leitura.scalar(text("SELECT COUNT(*) FROM conteudos_conteineres_catalogo"))
            == 0
        )

def test_importar_lote_integrado_propaga_falha_de_rollback(
    engine_catalogo_conteineres, persistencia_conteiner_sqlite, monkeypatch
):
    """Propaga a falha exposta do rollback, preservando o erro de processamento no contexto."""
    
    engine = engine_catalogo_conteineres
    erro_processamento = RuntimeError("Falha no conteúdo")
    erro_rollback = RuntimeError("Falha no rollback")
    persistir = Mock(side_effect=erro_processamento)
    monkeypatch.setattr(
        importacao_conteineres, "persistir_conteudo_conteiner_catalogo", persistir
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
        importar_lote_integrado(
            engine, preparar_lotes_integrados(registros_caixas_com_conteudos(1))[0]
        )
    assert falha.value is erro_rollback
    assert falha.value.__context__ is erro_processamento
    persistir.assert_called_once()

@pytest.mark.parametrize(
    "fase", 
    ["commit", "Connection.close()"]
)

def test_importar_lote_integrado_propaga_falha_apos_gravacao_efetivada(
    engine_catalogo_conteineres,
    persistencia_conteiner_sqlite,
    persistencia_conteudo_sqlite,
    monkeypatch,
    fase,
):
    """Propaga falhas expostas após a gravação conjunta sem repetir a operação."""
    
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
            importar_lote_integrado(
                engine, preparar_lotes_integrados(registros_caixas_com_conteudos(1))[0]
            )
    assert falha.value is erro
    persistencia_conteiner_sqlite.assert_called_once()
    assert persistencia_conteudo_sqlite.call_count == 3
    with engine.connect() as leitura:
        assert leitura.scalar(text("SELECT COUNT(*) FROM conteineres_catalogo")) == 1
        assert (
            leitura.scalar(text("SELECT COUNT(*) FROM conteudos_conteineres_catalogo"))
            == 3
        )

def test_preparacao_exclusiva_conserva_contrato_anterior():
    """Mantém o fluxo exclusivo de contêineres independente dos campos de conteúdo."""
    
    registro = {**registros_caixas(1)[0], "contains": "formato inválido"}
    assert preparar_lotes([registro]) == [
        (ConteinerCatalogoDTO("csgo_api", "crate-000", "Caixa 0"),)
    ]
    with pytest.raises(TypeError, match="contains"):
        preparar_lotes_integrados([registro])