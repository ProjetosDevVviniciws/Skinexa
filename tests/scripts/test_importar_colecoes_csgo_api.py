import os
import subprocess
import sys
from contextlib import contextmanager
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
from pymysql.err import IntegrityError as ErroIntegridadePyMySQL
from pymysql.err import OperationalError as ErroOperacionalPyMySQL
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError

from scripts import importar_colecoes_csgo_api as script
from skinexa.integrations.catalogo.csgo_api_client import ErroCSGOAPI
from skinexa.services.catalogo import importacao_colecoes, validacao_colecoes

def criar_registros(total):
    """Cria coleções com identidades distintas e espaços para normalização."""
    
    return [
        {
            "id": (" " if indice % 2 else "") + f"collection-{indice:03d}",
            "name": f"Coleção {indice}",
            "contains": [{"id": f"skin-{indice:03d}"}],
        }
        for indice in range(total)
    ]

@pytest.fixture
def ambiente(monkeypatch):
    """Isola o cliente HTTP, as transações e a confirmação do operador."""
    
    url = URL.create(
        "mysql+pymysql",
        username="usuario-secreto",
        password="senha-secreta",
        host="mysql.exemplo",
        database="skinexa",
        query={"charset": "utf8mb4"},
    )
    engine = Mock(url=url)
    entrada = Mock(return_value="APLICAR")
    terminal = Mock()
    terminal.isatty.return_value = True
    buscar = Mock(return_value=criar_registros(1))
    carregar_engine = Mock(return_value=engine)
    persistir = Mock(
        return_value={
            "colecoes_processadas": 1,
            "relacionamentos_processados": 2,
            "skin_ids_sem_correspondencia": 0,
        },
    )
    monkeypatch.setattr(script, "buscar_itens_csgo_api", buscar)
    monkeypatch.setattr(script, "_carregar_engine", carregar_engine)
    monkeypatch.setattr(
        script, "importar_lote_colecoes_preparadas_csgo_api_transacional", persistir
    )
    monkeypatch.setattr(script.sys, "stdin", terminal)
    monkeypatch.setattr("builtins.input", entrada)

    return SimpleNamespace(
        engine=engine,
        entrada=entrada,
        terminal=terminal,
        buscar=buscar,
        carregar_engine=carregar_engine,
        persistir=persistir,
    )

@pytest.mark.parametrize("argumentos", [[], ["--renovar-pool", "1"]])
def test_previa_conta_skins_distintas_sem_gravar(ambiente, capsys, argumentos):
    """Mostra totais e avisos da API sem carregar o engine."""
    
    registros = criar_registros(2)
    registros[0]["contains"].append({"id": " skin-000 "})
    registros[1]["contains"] = []
    ambiente.buscar.return_value = registros

    assert script.main(argumentos) == 0

    saida = capsys.readouterr()
    assert "Coleções validadas: 2" in saida.out
    assert "skin_ids distintos: 1" in saida.out
    assert "Lotes previstos: 1" in saida.out
    assert "Aviso: 1 coleção(ões) sem skin_ids" in saida.out
    assert "relacionamentos_processados" not in saida.out
    assert saida.err == ""
    ambiente.buscar.assert_called_once_with("collections")
    ambiente.carregar_engine.assert_not_called()
    ambiente.engine.begin.assert_not_called()
    ambiente.engine.dispose.assert_not_called()
    ambiente.persistir.assert_not_called()
    ambiente.entrada.assert_not_called()

def test_previa_em_processo_novo_independe_da_configuracao_do_banco():
    """Carrega a CLI e executa a prévia mesmo com uma URL de banco inválida."""
    
    codigo = """
import sys
from unittest.mock import Mock, patch
sys.path.insert(0, "src")
with patch("requests.sessions.Session.request", side_effect=AssertionError):
    from scripts import importar_colecoes_csgo_api as script
    script.buscar_itens_csgo_api = Mock(return_value=[
        {"id": "collection-001", "name": "Colecao", "contains": []}
    ])
    raise SystemExit(script.main([]))
"""
    resultado = subprocess.run(
        [sys.executable, "-B", "-X", "utf8", "-c", codigo],
        env={**os.environ, "DATABASE_URL": "url-de-banco-invalida"},
        capture_output=True,
        encoding="utf-8",
        timeout=20,
        check=False,
    )

    assert resultado.returncode == 0, resultado.stderr
    assert "Coleções validadas: 1" in resultado.stdout
    assert resultado.stderr == ""

@pytest.mark.parametrize(
    "argumentos", 
    [
        [], 
        ["--aplicar"]
    ],
)

def test_conjunto_vazio_termina_sem_pedir_confirmacao(ambiente, capsys, argumentos):
    """Trata lista vazia como execução sem lotes, inclusive com --aplicar."""
    
    ambiente.buscar.return_value = []

    assert script.main(argumentos) == 0

    saida = capsys.readouterr()
    assert "Lotes previstos: 0" in saida.out
    assert "Nenhuma coleção disponível" in saida.out
    ambiente.carregar_engine.assert_not_called()
    ambiente.entrada.assert_not_called()
    ambiente.persistir.assert_not_called()

@pytest.mark.parametrize(
    "falha",
    [
        "estrutura",
        "identidade",
        "skin"
    ]
)

def test_validacao_global_interrompe_antes_da_persistencia(ambiente, capsys, falha):
    """Rejeita dados inválidos e conflitos que cruzariam a divisão de lotes."""
    
    registros = criar_registros(101)
    primeiro, ultimo = registros[0], registros[-1]
    if falha == "estrutura":
        del ultimo["contains"]
    elif falha == "identidade":
        ultimo["id"] = f" {primeiro['id']} "
    else:
        ultimo["contains"] = [{"id": " skin-000 "}]
    ambiente.buscar.return_value = registros

    assert script.main(["--aplicar"]) == 1

    saida = capsys.readouterr()
    assert "Validação global rejeitou" in saida.err
    ambiente.carregar_engine.assert_not_called()
    ambiente.entrada.assert_not_called()
    ambiente.persistir.assert_not_called()

@pytest.mark.parametrize(
    "resposta", 
    [
        "",
        "não",
        "aplicar",
        EOFError()
    ]
)

def test_confirmacao_negada_ou_interrompida_cancela_gravacao(
    ambiente, capsys, resposta,
):
    """Exige a palavra APLICAR e cancela com resposta diferente ou fim de entrada."""
    
    if isinstance(resposta, EOFError):
        ambiente.entrada.side_effect = resposta
    else:
        ambiente.entrada.return_value = resposta

    assert script.main(["--aplicar"]) == 1

    saida = capsys.readouterr()
    assert "Gravação cancelada" in saida.err
    assert "Coleções a aplicar: 1" in saida.out
    assert "banco skinexa no servidor mysql.exemplo (porta 3306)" in saida.out
    ambiente.entrada.assert_called_once()
    ambiente.engine.begin.assert_not_called()
    ambiente.persistir.assert_not_called()

def test_ambiente_nao_interativo_impede_gravacao(ambiente, capsys):
    """Recusa --aplicar em entrada redirecionada antes de acessar o engine."""
    
    ambiente.terminal.isatty.return_value = False

    assert script.main(["--aplicar"]) == 1

    assert "terminal interativo" in capsys.readouterr().err
    ambiente.carregar_engine.assert_not_called()
    ambiente.entrada.assert_not_called()
    ambiente.persistir.assert_not_called()

@pytest.mark.parametrize(
    "alteracoes",
    [
        {"database": ""},
        {"host": ""},
        {"drivername": "sqlite"},
        {"query": {"unix_socket": "/run/mysql.sock"}},
        {"query": {"db": "outro_banco"}},
        {"database": "http://usuario:senha@outro"},
    ],
)

def test_destino_ambiguo_impede_confirmacao(ambiente, capsys, alteracoes):
    """Recusa um destino ausente ou divergente antes de exibi-lo ou gravar."""
    
    ambiente.engine.url = ambiente.engine.url.set(**alteracoes)

    assert script.main(["--aplicar"]) == 1

    saida = capsys.readouterr()
    assert "identificar com segurança o destino MySQL" in saida.err
    assert "Destino configurado" not in saida.out
    assert "usuario:senha" not in saida.out + saida.err
    ambiente.entrada.assert_not_called()
    ambiente.persistir.assert_not_called()

def test_falha_do_cliente_externo_interrompe_validacao(ambiente, capsys):
    """Encerra a operação diante de falha HTTP sem consultar o destino."""
    
    ambiente.buscar.side_effect = ErroCSGOAPI("detalhe interno do cliente")

    assert script.main(["--aplicar"]) == 1

    saida = capsys.readouterr()
    assert "Falha ao obter as coleções" in saida.err
    assert "detalhe interno" not in saida.err
    ambiente.carregar_engine.assert_not_called()
    ambiente.persistir.assert_not_called()

@pytest.mark.parametrize(
    "inverter", 
    [
        False, 
        True,
    ],
)

def test_aplicacao_valida_uma_vez_e_preserva_ordem_canonica(ambiente, capsys, inverter):
    """Valida os 201 registros antes de aplicar lotes canônicos de 100, 100 e 1."""
    
    registros = criar_registros(201)
    if inverter:
        registros.reverse()
    original = deepcopy(registros)
    ambiente.buscar.return_value = registros

    normalizar = validacao_colecoes.normalizar_colecao_com_skin_ids_csgo_api
    with pytest.MonkeyPatch.context() as contexto:
        normalizador = Mock(wraps=normalizar)
        contexto.setattr(
            validacao_colecoes, "normalizar_colecao_com_skin_ids_csgo_api", normalizador
        )

        def aplicar(engine, lote, *, informar_fase):
            assert normalizador.call_count == 201
            ambiente.entrada.assert_called_once()
            assert engine is ambiente.engine
            return {
                "colecoes_processadas": len(lote),
                "relacionamentos_processados": 2 * len(lote),
                "skin_ids_sem_correspondencia": 1,
            }

        ambiente.persistir.side_effect = aplicar
        assert script.main(["--aplicar"]) == 0

    lotes = [chamada.args[1] for chamada in ambiente.persistir.call_args_list]
    assert [len(lote) for lote in lotes] == [100, 100, 1]
    assert [(colecao.fonte, colecao.id_externo) for lote in lotes for colecao, _ in lote] == [
        ("csgo_api", f"collection-{indice:03d}") for indice in range(201)
    ]
    assert [skin_ids for lote in lotes for _, skin_ids in lote] == [
        {f"skin-{indice:03d}"} for indice in range(201)
    ]
    assert normalizador.call_count == 201
    assert registros == original
    saida = capsys.readouterr()
    assert "Lotes confirmados: 3/3" in saida.out
    assert "colecoes_processadas: 201" in saida.out
    assert "relacionamentos_processados: 402" in saida.out
    assert "skin_ids_sem_correspondencia: 3" in saida.out
    assert "incluem vínculos já existentes" in saida.out
    assert "usuario-secreto" not in saida.out + saida.err
    assert "senha-secreta" not in saida.out + saida.err

@pytest.mark.parametrize("opcoes_pool", [["--renovar-pool"], ["--renovar-pool", "2"]])
def test_excecao_no_commit_interrompe_sem_retry_e_preserva_resumo(
    ambiente, monkeypatch, capsys, opcoes_pool,
):
    """Preserva o primeiro lote e não renova o pool após um commit incerto."""
    
    ambiente.buscar.return_value = criar_registros(201)
    contextos = [MagicMock(), MagicMock()]
    conexoes = [Mock(), Mock()]
    for contexto, conexao in zip(contextos, conexoes, strict=True):
        contexto.__enter__.return_value = conexao
        contexto.__exit__.return_value = False

    segredo = "mysql+pymysql://usuario-secreto:senha-secreta@mysql.exemplo/skinexa"
    contextos[1].__exit__.side_effect = OperationalError(
        "COMMIT", None, ErroOperacionalPyMySQL(2013, segredo),
        connection_invalidated=True,
    )
    ambiente.engine.begin.side_effect = contextos
    associar = Mock(return_value=(1, 2, 1))
    monkeypatch.setattr(importacao_colecoes, "associar_itens_colecao_catalogo", associar)
    ambiente.persistir.side_effect = (
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional
    )

    assert script.main(["--aplicar", *opcoes_pool]) == 1

    assert ambiente.persistir.call_count == 2
    assert ambiente.engine.begin.call_count == 2
    ambiente.engine.dispose.assert_not_called()
    assert associar.call_count == 200
    assert [chamada.args[0] for chamada in associar.call_args_list] == (
        [conexoes[0]] * 100 + [conexoes[1]] * 100
    )
    for contexto in contextos:
        contexto.__exit__.assert_called_once_with(None, None, None)

    saida = capsys.readouterr()
    assert "Lotes confirmados: 1/3" in saida.out
    assert "colecoes_processadas: 100" in saida.out
    assert "relacionamentos_processados: 200" in saida.out
    assert "skin_ids_sem_correspondencia: 100" in saida.out
    assert "Lotes não tentados: 1" in saida.out
    assert "Lote 2/3 com resultado não confirmado" in saida.err
    assert "Reconcilie manualmente" in saida.err
    assert "tentativa 1/3, commit ou encerramento" in saida.err
    log = saida.out + saida.err
    assert "rollback" not in log.lower()
    assert "usuario-secreto" not in log
    assert "senha-secreta" not in log
    assert segredo not in log

def test_falha_ao_configurar_destino_nao_expoe_url(ambiente, capsys):
    """Suprime detalhes da configuração se o engine não puder ser carregado."""
    
    ambiente.carregar_engine.side_effect = ValueError(
        "mysql+pymysql://usuario-secreto:senha-secreta@mysql.exemplo/skinexa"
    )

    assert script.main(["--aplicar"]) == 1

    saida = capsys.readouterr()
    assert "identificar com segurança o destino" in saida.err
    assert "senha-secreta" not in saida.out + saida.err
    ambiente.entrada.assert_not_called()
    ambiente.persistir.assert_not_called()

@pytest.mark.parametrize(
    ("opcoes_pool", "total_lotes", "renovacoes"),
    [
        ([], 11, []),
        (["--renovar-pool"], 9, []),
        (["--renovar-pool"], 10, []),
        (["--renovar-pool"], 11, [10]),
        (["--renovar-pool", "2"], 7, [2, 4, 6]),
    ],
)

def test_renova_pool_somente_entre_lotes_confirmados(
    ambiente, monkeypatch, capsys, opcoes_pool, total_lotes, renovacoes,
):
    """Renova no intervalo configurado, após sair da transação e antes do próximo lote."""
    
    monkeypatch.setattr(script, "TAMANHO_LOTE", 1)
    ambiente.buscar.return_value = criar_registros(total_lotes)
    transacao_ativa = False
    confirmados = 0
    renovacoes_observadas = []

    @contextmanager
    def transacao():
        nonlocal transacao_ativa, confirmados
        transacao_ativa = True
        try:
            yield Mock()
            confirmados += 1
        finally:
            transacao_ativa = False

    def renovar():
        assert not transacao_ativa
        assert ambiente.engine.begin.call_count == confirmados
        renovacoes_observadas.append(confirmados)

    ambiente.engine.begin.side_effect = transacao
    ambiente.engine.dispose.side_effect = renovar
    ambiente.persistir.side_effect = (
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional
    )
    monkeypatch.setattr(
        importacao_colecoes, "associar_itens_colecao_catalogo", Mock(return_value=(1, 2, 1))
    )

    assert script.main(["--aplicar", *opcoes_pool]) == 0

    assert renovacoes_observadas == renovacoes
    assert ambiente.engine.dispose.call_count == len(renovacoes)
    assert ambiente.engine.begin.call_count == total_lotes
    saida = capsys.readouterr()
    assert f"Lotes confirmados: {total_lotes}/{total_lotes}" in saida.out
    assert f"colecoes_processadas: {total_lotes}" in saida.out
    assert f"relacionamentos_processados: {2 * total_lotes}" in saida.out
    assert f"skin_ids_sem_correspondencia: {total_lotes}" in saida.out
    assert saida.err == ""

def test_falha_na_renovacao_interrompe_e_preserva_lotes_confirmados(ambiente, capsys):
    """Distingue a falha de manutenção de um lote com commit incerto."""
    
    ambiente.buscar.return_value = criar_registros(201)
    ambiente.persistir.return_value = {
        "colecoes_processadas": 100,
        "relacionamentos_processados": 120,
        "skin_ids_sem_correspondencia": 3,
    }
    ambiente.engine.dispose.side_effect = RuntimeError("senha-secreta")

    assert script.main(["--aplicar", "--renovar-pool", "1"]) == 1

    ambiente.engine.dispose.assert_called_once_with()
    ambiente.persistir.assert_called_once()
    saida = capsys.readouterr()
    assert "Lotes confirmados: 1/3" in saida.out
    assert "Lotes não tentados: 2" in saida.out
    assert "colecoes_processadas: 100" in saida.out
    assert "relacionamentos_processados: 120" in saida.out
    assert "skin_ids_sem_correspondencia: 3" in saida.out
    assert "Falha na renovação preventiva do pool" in saida.err
    assert "resultado não confirmado" not in saida.err
    assert "senha-secreta" not in saida.out + saida.err

@pytest.mark.parametrize(
    "intervalo", 
    ["0", "-1", "abc", "1.5"]
)

def test_rejeita_intervalo_invalido_antes_de_consultar_api(ambiente, capsys, intervalo):
    """Recusa intervalos inválidos antes de consultar a API ou carregar o engine."""
    
    with pytest.raises(SystemExit) as erro:
        script.main(["--aplicar", "--renovar-pool", intervalo])

    assert erro.value.code == 2
    assert "--renovar-pool" in capsys.readouterr().err
    ambiente.buscar.assert_not_called()
    ambiente.carregar_engine.assert_not_called()

def criar_erro_mysql(codigo, *, invalidada=True):
    """Cria uma exceção SQLAlchemy com código estruturado do PyMySQL."""
    
    return OperationalError(
        None, None, ErroOperacionalPyMySQL(codigo, "senha-secreta"),
        connection_invalidated=invalidada,
    )

@pytest.mark.parametrize(
    ("codigo", "invalidada"),
    [(2006, False), (2013, True)]
)

def test_recupera_desconexao_na_abertura_sem_repetir_lote_confirmado(
    ambiente, monkeypatch, capsys, codigo, invalidada,
):
    """Repete a abertura do mesmo lote e soma apenas os resultados confirmados."""
    
    monkeypatch.setattr(script, "TAMANHO_LOTE", 1)
    ambiente.buscar.return_value = criar_registros(2)
    contextos = [MagicMock() for _ in range(3)]
    contextos[1].__enter__.side_effect = criar_erro_mysql(codigo, invalidada=invalidada)
    ambiente.engine.begin.side_effect = contextos
    ambiente.persistir.side_effect = (
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional
    )
    associar = Mock(side_effect=[(1, 2, 0), (2, 4, 1)])
    monkeypatch.setattr(importacao_colecoes, "associar_itens_colecao_catalogo", associar)
    if not invalidada:
        def recuperar_pool():
            contextos[0].__exit__.assert_called_once_with(None, None, None)
            contextos[1].__exit__.assert_not_called()
            contextos[2].__enter__.assert_not_called()
        ambiente.engine.dispose.side_effect = recuperar_pool

    assert script.main(["--aplicar"]) == 0

    chamadas = ambiente.persistir.call_args_list
    assert len(chamadas) == 3
    assert chamadas[1].args[1] is chamadas[2].args[1]
    assert [c.args[1].id_externo for c in associar.call_args_list] == [
        "collection-000", "collection-001"
    ]
    assert ambiente.engine.dispose.call_count == int(not invalidada)
    ambiente.buscar.assert_called_once_with("collections")
    saida = capsys.readouterr()
    assert "Lotes confirmados: 2/2" in saida.out
    assert "colecoes_processadas: 2" in saida.out
    assert "relacionamentos_processados: 6" in saida.out
    assert "skin_ids_sem_correspondencia: 1" in saida.out
    assert f"Lote 2/2, tentativa 1/3: desconexão MySQL {codigo} na abertura." in saida.err
    assert "senha-secreta" not in saida.err

def test_esgota_tres_tentativas_totais_de_abertura(ambiente, capsys):
    """Encerra após três aberturas malsucedidas e não renova o pool ao desistir."""
    
    ambiente.engine.begin.side_effect = criar_erro_mysql(2006, invalidada=False)
    ambiente.persistir.side_effect = (
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional
    )

    assert script.main(["--aplicar"]) == 1

    assert ambiente.engine.begin.call_count == 3
    assert ambiente.engine.dispose.call_count == 2
    saida = capsys.readouterr()
    assert "tentativa 3/3" in saida.err
    assert "limite de tentativas atingido" in saida.err
    assert "Lotes confirmados: 0/1" in saida.out

@pytest.mark.parametrize(
    "erro",
    [
        criar_erro_mysql(1045, invalidada=False),
        criar_erro_mysql(1205),
        criar_erro_mysql(1213),
        DBAPIError(None, None, ErroOperacionalPyMySQL("2013 senha-secreta")),
        DBAPIError(None, None, RuntimeError(2013), connection_invalidated=True),
        IntegrityError(None, None, ErroIntegridadePyMySQL(1062, "senha-secreta")),
    ],
)

def test_falha_na_abertura_sem_codigo_e_driver_previstos_nao_repete(
    ambiente, capsys, erro,
):
    """Recusa códigos e exceções fora da política, mesmo com invalidação."""
    
    ambiente.engine.begin.side_effect = erro
    ambiente.persistir.side_effect = (
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional
    )

    assert script.main(["--aplicar"]) == 1

    ambiente.engine.begin.assert_called_once_with()
    ambiente.engine.dispose.assert_not_called()
    saida = capsys.readouterr()
    assert "falha na fase de abertura" in saida.err
    assert "senha-secreta" not in saida.err

def test_desconexao_sem_fase_identificada_nao_repete(ambiente, capsys):
    """Mantém o resultado incerto quando o wrapper não informou uma fase."""
    
    ambiente.persistir.side_effect = criar_erro_mysql(2013)

    assert script.main(["--aplicar"]) == 1

    ambiente.persistir.assert_called_once()
    ambiente.engine.dispose.assert_not_called()
    assert "fase desconhecida" in capsys.readouterr().err

@pytest.mark.parametrize(
    "erro", 
    [criar_erro_mysql(2013), ValueError("Conflito de coleção")]
)

def test_falha_durante_processamento_nao_repete_lote(
    ambiente, monkeypatch, capsys, erro,
):
    """Verifica o rollback em SQLite de gravações do lote e a ausência de retry."""
    
    ambiente.buscar.return_value = criar_registros(2)
    sqlite = create_engine("sqlite+pysqlite:///:memory:")
    ambiente.engine.begin.side_effect = sqlite.begin
    ambiente.persistir.side_effect = (
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional
    )

    def associar(conexao, colecao, skin_ids):
        conexao.execute(
            text("INSERT INTO colecoes (id) VALUES (:id)"),
            {"id": colecao.id_externo},
        )
        if colecao.id_externo == "collection-001":
            raise erro
        return 1, 1, 0

    monkeypatch.setattr(importacao_colecoes, "associar_itens_colecao_catalogo", associar)
    try:
        with sqlite.begin() as conexao:
            conexao.execute(text("CREATE TABLE colecoes (id TEXT PRIMARY KEY)"))

        assert script.main(["--aplicar"]) == 1

        with sqlite.connect() as conexao:
            assert conexao.execute(text("SELECT COUNT(*) FROM colecoes")).scalar_one() == 0
    finally:
        sqlite.dispose()

    ambiente.engine.begin.assert_called_once_with()
    ambiente.engine.dispose.assert_not_called()
    saida = capsys.readouterr()
    assert "falha na fase de processamento" in saida.err
    assert "colecoes_processadas: 0" in saida.out

def test_falha_na_recuperacao_do_pool_interrompe_antes_de_nova_tentativa(
    ambiente, capsys,
):
    """Interrompe o retry se o descarte do pool falhar, sem divulgar a exceção."""
    
    ambiente.engine.begin.side_effect = criar_erro_mysql(2006, invalidada=False)
    ambiente.persistir.side_effect = (
        importacao_colecoes.importar_lote_colecoes_preparadas_csgo_api_transacional
    )
    ambiente.engine.dispose.side_effect = RuntimeError("senha-secreta")

    assert script.main(["--aplicar", "--renovar-pool", "1"]) == 1

    ambiente.engine.begin.assert_called_once_with()
    ambiente.engine.dispose.assert_called_once_with()
    saida = capsys.readouterr()
    assert "falha na recuperação do pool" in saida.err
    assert "senha-secreta" not in saida.err
    assert "Lotes confirmados: 0/1" in saida.out