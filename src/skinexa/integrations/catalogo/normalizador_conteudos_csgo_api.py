"""Normalização dos conteúdos dos contêineres da CSGO-API."""

from typing import Any

from skinexa.dto.catalogo.conteineres import (
    ConteudoConteinerCatalogoDTO,
    ConteudoConteinerPreparadoDTO,
)

FONTE_CSGO_API = "csgo_api"

TIPOS_CONTEUDOS_CSGO_API = {
    "contains",
    "contains_rare",
}

INDICE_PINTURA_MAXIMO = 4294967295

class ErroNormalizacaoConteudoCSGOAPI(ValueError):
    """Representa dados inválidos na normalização de conteúdos."""

def _obter_texto(
    valor: Any,
) -> str | None:
    """Normaliza um valor textual opcional."""

    if not isinstance(valor, str):
        return None

    texto = valor.strip()

    return texto or None

def _obter_nome_objeto(
    valor: Any,
) -> str | None:
    """Extrai o nome de um objeto fornecido pela origem."""

    if not isinstance(valor, dict):
        return None

    return _obter_texto(
        valor.get("name")
    )

def _texto_normalizado(valor: Any) -> bool:
    return isinstance(valor, str) and valor == _obter_texto(valor)

def _validar_indice_pintura(valor: Any) -> None:
    if valor is None:
        return
    if not isinstance(valor, int) or isinstance(valor, bool):
        raise ErroNormalizacaoConteudoCSGOAPI("Índice de pintura inválido.")
    if not 0 <= valor <= INDICE_PINTURA_MAXIMO:
        raise ErroNormalizacaoConteudoCSGOAPI(
            "Índice de pintura fora do intervalo permitido."
        )

def _obter_indice_pintura(
    valor: Any,
) -> int | None:
    """Converte o paint index externo para inteiro."""

    if valor is None:
        return None

    if isinstance(valor, bool) or not isinstance(valor, (str, int)):
        raise ErroNormalizacaoConteudoCSGOAPI("Índice de pintura inválido.")

    try:
        indice = int(valor)
    except ValueError as erro:
        raise ErroNormalizacaoConteudoCSGOAPI("Índice de pintura inválido.") from erro

    _validar_indice_pintura(indice)
    return indice

def validar_id_conteiner_catalogo(conteiner_catalogo_id: int) -> None:
    """Exige o ID interno positivo do contêiner associado."""
    
    if (
        not isinstance(conteiner_catalogo_id, int)
        or isinstance(conteiner_catalogo_id, bool)
        or conteiner_catalogo_id <= 0
    ):
        raise ErroNormalizacaoConteudoCSGOAPI("ID do contêiner inválido.")

def _validar_tipo_conteudo(valor: Any) -> str:
    if not isinstance(valor, str) or valor not in TIPOS_CONTEUDOS_CSGO_API:
        raise ErroNormalizacaoConteudoCSGOAPI("Tipo de conteúdo não suportado.")
    return valor

def _validar_id_externo(valor: Any) -> str:
    if not _texto_normalizado(valor):
        raise ErroNormalizacaoConteudoCSGOAPI("Conteúdo sem ID externo válido.")
    if len(valor) > 150:
        raise ErroNormalizacaoConteudoCSGOAPI(
            "ID externo do conteúdo excede 150 caracteres."
        )
    return valor

def _validar_nome(valor: Any) -> str:
    if not _texto_normalizado(valor):
        raise ErroNormalizacaoConteudoCSGOAPI("Conteúdo sem nome válido.")
    if len(valor) > 255:
        raise ErroNormalizacaoConteudoCSGOAPI("Nome do conteúdo excede 255 caracteres.")
    return valor

def _validar_raridade(valor: Any) -> None:
    if valor is not None:
        if not _texto_normalizado(valor):
            raise ErroNormalizacaoConteudoCSGOAPI("Raridade do conteúdo inválida.")
        if len(valor) > 100:
            raise ErroNormalizacaoConteudoCSGOAPI(
                "Raridade do conteúdo excede 100 caracteres."
            )

def _validar_fase(valor: Any) -> None:
    if valor is not None:
        if not _texto_normalizado(valor):
            raise ErroNormalizacaoConteudoCSGOAPI("Fase do conteúdo inválida.")
        if len(valor) > 100:
            raise ErroNormalizacaoConteudoCSGOAPI(
                "Fase do conteúdo excede 100 caracteres."
            )

def validar_conteudo_preparado_csgo_api(
    conteudo: ConteudoConteinerPreparadoDTO,
) -> None:
    """Valida todos os campos de um conteúdo preparado da CSGO-API."""
    
    if not isinstance(conteudo.fonte, str) or conteudo.fonte != FONTE_CSGO_API:
        raise ErroNormalizacaoConteudoCSGOAPI("O conteúdo deve ser da CSGO-API.")
    _validar_tipo_conteudo(conteudo.tipo_conteudo)
    _validar_id_externo(conteudo.id_externo_conteudo)
    _validar_nome(conteudo.nome_conteudo)
    _validar_raridade(conteudo.raridade)
    _validar_indice_pintura(conteudo.indice_pintura)
    _validar_fase(conteudo.nome_fase)
    if conteudo.url_imagem is not None and not _texto_normalizado(conteudo.url_imagem):
        raise ErroNormalizacaoConteudoCSGOAPI("Imagem do conteúdo inválida.")

def _validar_registro(registro: Any) -> None:
    if not isinstance(registro, dict):
        raise ErroNormalizacaoConteudoCSGOAPI("Registro de conteúdo inválido.")

def _normalizar_dados_conteudo(
    registro: dict[str, Any],
    tipo_conteudo: str,
) -> ConteudoConteinerPreparadoDTO:
    tipo_normalizado = _validar_tipo_conteudo(_obter_texto(tipo_conteudo))
    id_externo = _validar_id_externo(_obter_texto(registro.get("id")))
    nome = _validar_nome(_obter_texto(registro.get("name")))

    raridade = _obter_nome_objeto(registro.get("rarity"))
    _validar_raridade(raridade)
    indice_pintura = _obter_indice_pintura(registro.get("paint_index"))

    fase_origem = registro.get("phase")
    if isinstance(fase_origem, dict):
        nome_fase = _obter_nome_objeto(fase_origem)
    else:
        nome_fase = _obter_texto(fase_origem)
    _validar_fase(nome_fase)

    return ConteudoConteinerPreparadoDTO(
        fonte=FONTE_CSGO_API,
        id_externo_conteudo=id_externo,
        nome_conteudo=nome,
        tipo_conteudo=tipo_normalizado,
        raridade=raridade,
        indice_pintura=indice_pintura,
        nome_fase=nome_fase,
        url_imagem=_obter_texto(registro.get("image")),
    )

def normalizar_conteudo_csgo_api_sem_vinculo(
    registro: dict[str, Any],
    *,
    tipo_conteudo: str,
) -> ConteudoConteinerPreparadoDTO:
    """Normaliza um conteúdo antes da resolução do ID interno do contêiner."""
    
    _validar_registro(registro)
    return _normalizar_dados_conteudo(registro, tipo_conteudo)

def vincular_conteudo_preparado_ao_conteiner(
    conteudo: ConteudoConteinerPreparadoDTO,
    *,
    conteiner_catalogo_id: int,
) -> ConteudoConteinerCatalogoDTO:
    """Constrói o DTO de persistência com o ID interno do contêiner."""
    
    validar_id_conteiner_catalogo(conteiner_catalogo_id)
    return ConteudoConteinerCatalogoDTO(
        conteiner_catalogo_id=conteiner_catalogo_id,
        fonte=conteudo.fonte,
        id_externo_conteudo=conteudo.id_externo_conteudo,
        nome_conteudo=conteudo.nome_conteudo,
        tipo_conteudo=conteudo.tipo_conteudo,
        raridade=conteudo.raridade,
        indice_pintura=conteudo.indice_pintura,
        nome_fase=conteudo.nome_fase,
        url_imagem=conteudo.url_imagem,
    )

def normalizar_conteudo_csgo_api(
    registro: dict[str, Any],
    *,
    conteiner_catalogo_id: int,
    tipo_conteudo: str,
) -> ConteudoConteinerCatalogoDTO:
    """
    Normaliza um conteúdo de contêiner da CSGO-API.

    O identificador interno do contêiner deve ser
    previamente resolvido pela camada de serviço.
    """
    
    _validar_registro(registro)
    validar_id_conteiner_catalogo(conteiner_catalogo_id)
    conteudo = _normalizar_dados_conteudo(registro, tipo_conteudo)
    return vincular_conteudo_preparado_ao_conteiner(
        conteudo, conteiner_catalogo_id=conteiner_catalogo_id
    )