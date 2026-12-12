"""Valida e importa as coleções relacionais da CSGO-API."""

import argparse
import re
import sys
from collections.abc import Sequence

from pymysql.constants.CR import CR_SERVER_GONE_ERROR, CR_SERVER_LOST
from pymysql.err import OperationalError as ErroOperacionalPyMySQL
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError

from skinexa.integrations.catalogo.csgo_api_client import (
    ErroCSGOAPI,
    buscar_itens_csgo_api,
)
from skinexa.services.catalogo.importacao_colecoes import (
    FaseImportacaoLote,
    importar_lote_colecoes_preparadas_csgo_api_transacional,
)
from skinexa.services.catalogo.validacao_colecoes import (
    ColecaoPreparada,
    preparar_colecoes_csgo_api,
)

TAMANHO_LOTE = 100
INTERVALO_RENOVACAO_POOL = 10
MAXIMO_TENTATIVAS_POR_LOTE = 3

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

def _identificar_desconexao(erro: BaseException) -> tuple[int, bool] | None:
    """Identifica desconexões previstas pelo código estruturado do PyMySQL."""
    if not isinstance(erro, DBAPIError):
        return None
    origem = erro.orig
    if not isinstance(origem, ErroOperacionalPyMySQL) or not origem.args:
        return None
    codigo = origem.args[0]
    if type(codigo) is int and codigo in (CR_SERVER_GONE_ERROR, CR_SERVER_LOST):
        return codigo, erro.connection_invalidated
    return None

def _persistir_lote_com_recuperacao(
    engine: Engine,
    lote: Sequence[ColecaoPreparada],
    numero_lote: int,
    total_lotes: int,
) -> dict[str, int] | None:
    """Repete o lote somente quando a desconexão precedeu o processamento."""
    fase: FaseImportacaoLote | None = None

    def informar_fase(nova_fase: FaseImportacaoLote) -> None:
        nonlocal fase
        fase = nova_fase

    for tentativa in range(1, MAXIMO_TENTATIVAS_POR_LOTE + 1):
        fase = None
        prefixo = f"Lote {numero_lote}/{total_lotes}"
        progresso = f"tentativa {tentativa}/{MAXIMO_TENTATIVAS_POR_LOTE}"
        try:
            return importar_lote_colecoes_preparadas_csgo_api_transacional(
                engine, lote, informar_fase=informar_fase
            )
        except (Exception, KeyboardInterrupt) as erro:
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
                return None

            codigo, conexao_invalidada = desconexao
            print(
                f"{prefixo}, {progresso}: desconexão MySQL {codigo} na abertura.",
                file=sys.stderr,
            )
            if tentativa == MAXIMO_TENTATIVAS_POR_LOTE:
                print(f"{prefixo}: limite de tentativas atingido.", file=sys.stderr)
                return None

            # O checkout seguinte já descarta conexões invalidadas pelo SQLAlchemy.
            if not conexao_invalidada:
                try:
                    engine.dispose()
                except (Exception, KeyboardInterrupt):
                    print(
                        f"{prefixo}, {progresso}: falha na recuperação do pool.",
                        file=sys.stderr,
                    )
                    return None

    return None

def _persistir_lotes(
    engine: Engine,
    colecoes: Sequence[ColecaoPreparada],
    total_lotes: int,
    *,
    intervalo_renovacao: int | None = None,
) -> int:
    """Consolida apenas os lotes que retornaram após o commit."""
    resumo = {
        "colecoes_processadas": 0,
        "relacionamentos_processados": 0,
        "skin_ids_sem_correspondencia": 0,
    }
    lotes_confirmados = 0
    lote_sem_confirmacao = None
    falha_renovacao = False

    for inicio in range(0, len(colecoes), TAMANHO_LOTE):
        lote = colecoes[inicio : inicio + TAMANHO_LOTE]
        numero_lote = lotes_confirmados + 1
        resultado = _persistir_lote_com_recuperacao(
            engine, lote, numero_lote, total_lotes
        )
        if resultado is None:
            lote_sem_confirmacao = numero_lote
            break

        for campo in resumo:
            resumo[campo] += resultado[campo]
        lotes_confirmados += 1

        if (
            intervalo_renovacao is not None
            and lotes_confirmados < total_lotes
            and lotes_confirmados % intervalo_renovacao == 0
        ):
            try:
                engine.dispose()
            except (Exception, KeyboardInterrupt):
                falha_renovacao = True
                break

    print(f"Lotes confirmados: {lotes_confirmados}/{total_lotes}")
    for campo, total in resumo.items():
        print(f"{campo}: {total}")
    print("Relacionamentos processados incluem vínculos já existentes.")

    if lote_sem_confirmacao is not None:
        print(f"Lotes não tentados: {total_lotes - lote_sem_confirmacao}")
        return 1

    if falha_renovacao:
        print(
            "Falha na renovação preventiva do pool. "
            "A importação foi interrompida após o último lote confirmado.",
            file=sys.stderr,
        )
        print(f"Lotes não tentados: {total_lotes - lotes_confirmados}")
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