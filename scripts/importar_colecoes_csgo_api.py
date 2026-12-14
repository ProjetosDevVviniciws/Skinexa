"""Valida e importa as coleções relacionais da CSGO-API."""

import argparse
import re
import sys
from collections.abc import Sequence
from enum import StrEnum

from pymysql.constants.CR import CR_SERVER_GONE_ERROR, CR_SERVER_LOST
from pymysql.constants.ER import LOCK_DEADLOCK
from pymysql.err import OperationalError as ErroOperacionalPyMySQL
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError

from skinexa.integrations.catalogo.csgo_api_client import (
    ErroCSGOAPI,
    buscar_itens_csgo_api,
)
from skinexa.services.catalogo.importacao_colecoes import (
    ErroCommitLote,
    EstadoLoteColecoes,
    FaseImportacaoLote,
    importar_lote_colecoes_preparadas_csgo_api_transacional,
    ler_estado_lote_colecoes,
)
from skinexa.services.catalogo.validacao_colecoes import (
    ColecaoPreparada,
    preparar_colecoes_csgo_api,
)

TAMANHO_LOTE = 100
INTERVALO_RENOVACAO_POOL = 10
MAXIMO_TENTATIVAS_POR_LOTE = 3

class ResultadoLote(StrEnum):
    CONFIRMADO = "confirmado por COMMIT"
    RECONCILIADO = "reconciliado"
    REJEITADO = "rejeitado no COMMIT"
    NAO_RECONCILIADO = "não reconciliado"
    FALHOU = "falhou fora da reconciliação"

def _intervalo_positivo(valor: str) -> int:
    """Aceita somente intervalos positivos de renovação do pool."""
    
    intervalo = int(valor)
    if intervalo <= 0:
        raise argparse.ArgumentTypeError("O intervalo deve ser maior que zero.")
    return intervalo

def _carregar_engine() -> Engine:
    """Carrega a configuração de escrita somente no modo de aplicação."""
    
    from skinexa.database.connection import engine

    return engine

def _identificar_destino(engine: Engine) -> tuple[str, int, str]:
    """Identifica o destino TCP configurado sem expor a URL."""
    
    url = engine.url
    host, banco = url.host, url.database
    porta = 3306 if url.port is None else url.port
    opcoes_destino = {
        "host", "port", "db", "database", "unix_socket",
        "read_default_file", "read_default_group",
    }

    if (
        url.drivername != "mysql+pymysql"
        or not host
        or not re.fullmatch(r"[a-zA-Z0-9_.:%-]+", host)
        or not banco
        or not re.fullmatch(r"[\w.$-]+", banco)
        or not 1 <= porta <= 65535
        or opcoes_destino.intersection(url.query)
    ):
        raise ValueError("Destino MySQL não identificável.")

    return host, porta, banco

def _codigo_operacional_mysql(erro: BaseException | None) -> int | None:
    """Extrai o código inteiro de um erro operacional do PyMySQL."""
    
    if not isinstance(erro, DBAPIError):
        return None
    origem = erro.orig
    if not isinstance(origem, ErroOperacionalPyMySQL) or not origem.args:
        return None
    codigo = origem.args[0]
    return codigo if type(codigo) is int else None

def _identificar_desconexao(erro: BaseException | None) -> tuple[int, bool] | None:
    """Identifica desconexões previstas pelo código estruturado do PyMySQL."""
    
    codigo = _codigo_operacional_mysql(erro)
    if isinstance(erro, DBAPIError) and codigo in (CR_SERVER_GONE_ERROR, CR_SERVER_LOST):
        return codigo, erro.connection_invalidated
    return None

def _reconciliar_estado(
    engine: Engine,
    lote: Sequence[ColecaoPreparada],
    esperado: EstadoLoteColecoes,
    *,
    conexao_invalidada: bool,
) -> bool:
    """Compara o estado em outro checkout no mesmo destino."""
    
    try:
        if not conexao_invalidada:
            engine.dispose()
        with engine.connect() as conexao:
            conexao.execution_options(isolation_level="REPEATABLE READ")
            with conexao.begin():
                return ler_estado_lote_colecoes(conexao, lote) == esperado
    except (Exception, KeyboardInterrupt):
        return False

def _persistir_lote_com_recuperacao(
    engine: Engine,
    lote: Sequence[ColecaoPreparada],
    numero_lote: int,
    total_lotes: int,
) -> tuple[ResultadoLote, dict[str, int] | None, bool]:
    """Recupera a abertura ou verifica o estado após um commit incerto."""
    
    fase: FaseImportacaoLote | None = None
    estado: EstadoLoteColecoes | None = None
    resumo_provisorio: dict[str, int] | None = None

    def informar_fase(nova_fase: FaseImportacaoLote) -> None:
        nonlocal fase
        fase = nova_fase

    def informar_estado(
        resumo: dict[str, int], esperado: EstadoLoteColecoes | None
    ) -> None:
        nonlocal resumo_provisorio, estado
        resumo_provisorio, estado = resumo, esperado

    for tentativa in range(1, MAXIMO_TENTATIVAS_POR_LOTE + 1):
        fase = None
        estado = resumo_provisorio = None
        prefixo = f"Lote {numero_lote}/{total_lotes}"
        progresso = f"tentativa {tentativa}/{MAXIMO_TENTATIVAS_POR_LOTE}"
        try:
            resumo = importar_lote_colecoes_preparadas_csgo_api_transacional(
                engine, lote, informar_fase=informar_fase,
                informar_estado=informar_estado,
            )
            return ResultadoLote.CONFIRMADO, resumo, True
        except (Exception, KeyboardInterrupt) as erro:
            if fase is FaseImportacaoLote.LIBERACAO:
                print(f"{prefixo}: falha na liberação após COMMIT.", file=sys.stderr)
                return ResultadoLote.CONFIRMADO, resumo_provisorio, False

            if fase is FaseImportacaoLote.COMMIT and isinstance(erro, ErroCommitLote):
                causa = erro.__cause__
                liberacao_falhou = erro.erro_liberacao is not None
                if liberacao_falhou:
                    print(f"{prefixo}: falha na liberação após erro de COMMIT.", file=sys.stderr)
                if _codigo_operacional_mysql(causa) == LOCK_DEADLOCK:
                    print(
                        f"{prefixo}: COMMIT rejeitado pelo MySQL ({LOCK_DEADLOCK}).",
                        file=sys.stderr,
                    )
                    return ResultadoLote.REJEITADO, None, False
                desconexao_commit = _identificar_desconexao(causa)
                if (
                    not liberacao_falhou
                    and desconexao_commit is not None
                    and estado is not None
                    and _reconciliar_estado(
                        engine, lote, estado, conexao_invalidada=desconexao_commit[1]
                    )
                ):
                    print(f"{prefixo} reconciliado pelo estado persistido.")
                    return ResultadoLote.RECONCILIADO, resumo_provisorio, True

            desconexao = _identificar_desconexao(erro)
            if fase is not FaseImportacaoLote.ABERTURA or desconexao is None:
                if fase is None or fase is FaseImportacaoLote.COMMIT:
                    motivo = fase.value if fase is not None else "fase desconhecida"
                    print(
                        f"{prefixo} com resultado não confirmado ({progresso}, {motivo}). "
                        "Reconcilie manualmente o estado antes de uma nova tentativa.",
                        file=sys.stderr,
                    )
                else:
                    print(
                        f"{prefixo}, {progresso}: falha na fase de {fase.value}, "
                        "sem repetição automática.",
                        file=sys.stderr,
                    )
                resultado = (
                    ResultadoLote.NAO_RECONCILIADO
                    if fase is FaseImportacaoLote.COMMIT
                    else ResultadoLote.FALHOU
                )
                return resultado, None, False

            codigo, conexao_invalidada = desconexao
            print(
                f"{prefixo}, {progresso}: desconexão MySQL {codigo} na abertura.",
                file=sys.stderr,
            )
            if tentativa == MAXIMO_TENTATIVAS_POR_LOTE:
                print(f"{prefixo}: limite de tentativas atingido.", file=sys.stderr)
                return ResultadoLote.FALHOU, None, False

            # O checkout seguinte já descarta conexões invalidadas pelo SQLAlchemy.
            if not conexao_invalidada:
                try:
                    engine.dispose()
                except (Exception, KeyboardInterrupt):
                    print(
                        f"{prefixo}, {progresso}: falha na recuperação do pool.",
                        file=sys.stderr,
                    )
                    return ResultadoLote.FALHOU, None, False

    return ResultadoLote.FALHOU, None, False

def _persistir_lotes(
    engine: Engine,
    colecoes: Sequence[ColecaoPreparada],
    total_lotes: int,
    *,
    intervalo_renovacao: int | None = None,
) -> int:
    """Consolida os lotes confirmados pelo commit ou pela leitura do estado."""
    
    resumo = {
        "colecoes_processadas": 0,
        "relacionamentos_processados": 0,
        "skin_ids_sem_correspondencia": 0,
    }
    contagem = dict.fromkeys(ResultadoLote, 0)
    interrompido = False
    falha_renovacao = False

    for numero_lote, inicio in enumerate(range(0, len(colecoes), TAMANHO_LOTE), 1):
        lote = colecoes[inicio : inicio + TAMANHO_LOTE]
        status, resultado, continuar = _persistir_lote_com_recuperacao(
            engine, lote, numero_lote, total_lotes
        )
        contagem[status] += 1
        if resultado is not None:
            for campo in resumo:
                resumo[campo] += resultado[campo]
        if not continuar:
            interrompido = True
            break

        if (
            intervalo_renovacao is not None
            and numero_lote < total_lotes
            and numero_lote % intervalo_renovacao == 0
        ):
            try:
                engine.dispose()
            except (Exception, KeyboardInterrupt):
                falha_renovacao = True
                break

    print(f"Lotes confirmados por COMMIT: {contagem[ResultadoLote.CONFIRMADO]}/{total_lotes}")
    print(f"Lotes reconciliados: {contagem[ResultadoLote.RECONCILIADO]}")
    print(f"Lotes rejeitados no COMMIT: {contagem[ResultadoLote.REJEITADO]}")
    print(f"Lotes não reconciliados: {contagem[ResultadoLote.NAO_RECONCILIADO]}")
    print(f"Lotes com falha fora da reconciliação: {contagem[ResultadoLote.FALHOU]}")
    print(f"Lotes não tentados: {total_lotes - sum(contagem.values())}")
    for campo, total in resumo.items():
        print(f"{campo}: {total}")
    print("Relacionamentos processados incluem vínculos já existentes.")

    if interrompido:
        return 1

    if falha_renovacao:
        print(
            "Falha na renovação preventiva do pool. "
            "A importação foi interrompida após o último lote confirmado.",
            file=sys.stderr,
        )
        return 1

    return 0

def main(argv: Sequence[str] | None = None) -> int:
    """Exibe a prévia ou aplica o lote de coleções após confirmação."""
    
    parser = argparse.ArgumentParser(
        description="Valida ou importa as coleções relacionais da CSGO-API.",
        allow_abbrev=False,
    )
    parser.add_argument(
        "--aplicar",
        action="store_true",
        help="Habilita a gravação após confirmação interativa.",
    )
    parser.add_argument(
        "--renovar-pool",
        nargs="?",
        type=_intervalo_positivo,
        const=INTERVALO_RENOVACAO_POOL,
        metavar="LOTES",
        help="Renova o pool entre lotes na aplicação (padrão ao habilitar: 10 lotes).",
    )
    argumentos = parser.parse_args(argv)

    try:
        registros = buscar_itens_csgo_api("collections")
    except ErroCSGOAPI:
        print("Falha ao obter as coleções da CSGO-API.", file=sys.stderr)
        return 1

    try:
        colecoes = preparar_colecoes_csgo_api(registros)
    except ValueError:
        print(
            "Validação global rejeitou o conjunto de coleções. "
            "Verifique a estrutura, identidades duplicadas ou skins em coleções diferentes.",
            file=sys.stderr,
        )
        return 1

    colecoes.sort(key=lambda entrada: (entrada[0].fonte, entrada[0].id_externo))
    total = len(colecoes)
    total_lotes = (total + TAMANHO_LOTE - 1) // TAMANHO_LOTE
    total_skins = sum(len(skin_ids) for _, skin_ids in colecoes)
    sem_skins = sum(not skin_ids for _, skin_ids in colecoes)

    print("Prévia da importação relacional de coleções")
    print(f"Coleções validadas: {total}")
    print(f"skin_ids distintos: {total_skins}")
    print(f"Lotes previstos: {total_lotes} (até {TAMANHO_LOTE} coleções por lote)")
    if not total:
        print("Nenhuma coleção disponível para importar.")
        return 0
    if sem_skins:
        print(f"Aviso: {sem_skins} coleção(ões) sem skin_ids.")

    if not argumentos.aplicar:
        return 0

    if not sys.stdin or not sys.stdin.isatty():
        print("A aplicação exige um terminal interativo.", file=sys.stderr)
        return 1

    try:
        engine = _carregar_engine()
        host, porta, banco = _identificar_destino(engine)
    except Exception:
        print("Não foi possível identificar com segurança o destino MySQL.", file=sys.stderr)
        return 1

    print(f"Destino configurado: banco {banco} no servidor {host} (porta {porta}).")
    print(f"Coleções a aplicar: {total}. Execute com um único escritor do catálogo.")
    try:
        confirmacao = input("Digite APLICAR para confirmar a gravação: ")
    except (EOFError, KeyboardInterrupt):
        confirmacao = ""

    if confirmacao != "APLICAR":
        print("Gravação cancelada.", file=sys.stderr)
        return 1

    return _persistir_lotes(
        engine,
        colecoes,
        total_lotes,
        intervalo_renovacao=argumentos.renovar_pool,
    )

if __name__ == "__main__":
    sys.exit(main())