"""Serviços de persistência dos contêineres do catálogo."""

from dataclasses import replace

from sqlalchemy.engine import Connection

from skinexa.database.queries.conteineres_catalogo import (
    inserir_ou_atualizar_conteiner_catalogo,
    obter_conteiner_catalogo_por_id_externo,
)

from skinexa.database.queries.variantes_itens_catalogo import (
    obter_item_catalogo_por_variante_externa,
)

from skinexa.dto.catalogo.conteineres import (
    ConteinerCatalogoDTO,
)

def persistir_conteiner_catalogo(
    conexao: Connection,
    conteiner: ConteinerCatalogoDTO,
) -> int:
    """
    Persiste um contêiner normalizado no catálogo.

    Insere ou atualiza o contêiner utilizando sua identidade
    externa (fonte, id_externo).

    Preserva valores opcionais existentes quando o DTO
    não fornece novas informações.

    Retorna o identificador interno do contêiner.

    A conexão e a transação são controladas pelo chamador.
    """

    return inserir_ou_atualizar_conteiner_catalogo(
        conexao,
        fonte=conteiner.fonte,
        id_externo=conteiner.id_externo,
        nome=conteiner.nome,
        item_catalogo_id=conteiner.item_catalogo_id,
        tipo_conteiner=conteiner.tipo_conteiner,
        url_imagem=conteiner.url_imagem,
    )

def validar_conteiner_csgo_api_sem_item_catalogo(conteiner: ConteinerCatalogoDTO) -> None:
    """Confere a fonte e a ausência de vínculo antes da resolução da variante."""
    if conteiner.fonte != "csgo_api" or conteiner.item_catalogo_id is not None:
        raise ValueError("O contêiner deve ser da CSGO-API e vir sem item comercial.")

def persistir_conteiner_csgo_api_com_item_catalogo(
    conexao: Connection,
    conteiner: ConteinerCatalogoDTO,
) -> int:
    """Persiste um contêiner normalizado e associa seu item comercial.

    A resolução usa a identidade externa do próprio contêiner. O chamador
    controla a transação e deve garantir um único escritor para o fluxo.
    """

    validar_conteiner_csgo_api_sem_item_catalogo(conteiner)

    item = obter_item_catalogo_por_variante_externa(
        conexao,
        fonte=conteiner.fonte,
        id_externo=conteiner.id_externo,
    )

    if item is None:
        return persistir_conteiner_catalogo(conexao, conteiner)

    item_catalogo_id = item["item_catalogo_id"]

    if item_catalogo_id is None:
        raise RuntimeError(
            "A variante do contêiner não tem item comercial cadastrado."
        )

    if item["app_id"] != 730 or item["tipo_item"] != "caixa":
        raise RuntimeError("O item comercial da variante deve ser uma caixa do CS2.")

    conteiner_existente = obter_conteiner_catalogo_por_id_externo(
        conexao,
        fonte=conteiner.fonte,
        id_externo=conteiner.id_externo,
    )

    if conteiner_existente is not None:
        item_vinculado = conteiner_existente["item_catalogo_id"]
        if item_vinculado is not None and item_vinculado != item_catalogo_id:
            raise RuntimeError(
                "O contêiner já está vinculado a outro item comercial."
            )

    return persistir_conteiner_catalogo(
        conexao,
        replace(conteiner, item_catalogo_id=item_catalogo_id),
    )
