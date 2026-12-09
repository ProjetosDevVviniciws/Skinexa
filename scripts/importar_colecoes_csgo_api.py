"""Valida e importa as coleções relacionais da CSGO-API."""

import argparse
import re
import sys
from collections.abc import Sequence

from sqlalchemy.engine import Engine

from skinexa.integrations.catalogo.csgo_api_client import (
    ErroCSGOAPI,
    buscar_itens_csgo_api,
)
from skinexa.services.catalogo.importacao_colecoes import (
    importar_lote_colecoes_preparadas_csgo_api_transacional,
)
from skinexa.services.catalogo.validacao_colecoes import (
    ColecaoPreparada,
    preparar_colecoes_csgo_api,
)

TAMANHO_LOTE = 100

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

def _persistir_lotes(
    engine: Engine,
    colecoes: Sequence[ColecaoPreparada],
    total_lotes: int,
) -> int:
    """Consolida apenas os lotes que retornaram após o commit."""
    resumo = {
        "colecoes_processadas": 0,
        "relacionamentos_processados": 0,
        "skin_ids_sem_correspondencia": 0,
    }
    lotes_confirmados = 0
    lote_sem_confirmacao = None

    for inicio in range(0, len(colecoes), TAMANHO_LOTE):
        lote = colecoes[inicio : inicio + TAMANHO_LOTE]
        try:
            resultado = importar_lote_colecoes_preparadas_csgo_api_transacional(
                engine, lote
            )
        except (Exception, KeyboardInterrupt):
            # A exceção pode ter ocorrido durante a confirmação do commit.
            lote_sem_confirmacao = lotes_confirmados + 1
            break

        for campo in resumo:
            resumo[campo] += resultado[campo]
        lotes_confirmados += 1

    print(f"Lotes confirmados: {lotes_confirmados}/{total_lotes}")
    for campo, total in resumo.items():
        print(f"{campo}: {total}")
    print("Relacionamentos processados incluem vínculos já existentes.")

    if lote_sem_confirmacao is not None:
        print(
            f"Lote {lote_sem_confirmacao}/{total_lotes} com resultado não confirmado. "
            "A importação foi interrompida. Reconcilie manualmente o estado "
            "antes de uma nova tentativa.",
            file=sys.stderr,
        )
        print(f"Lotes não tentados: {total_lotes - lote_sem_confirmacao}")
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

    return _persistir_lotes(engine, colecoes, total_lotes)

if __name__ == "__main__":
    sys.exit(main())