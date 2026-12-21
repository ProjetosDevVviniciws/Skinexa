"""Normalização dos contêineres fornecidos pela CSGO-API."""

from typing import Any

from skinexa.dto.catalogo.conteineres import (
    ConteinerCatalogoDTO,
)

FONTE_CSGO_API = "csgo_api"

class ErroNormalizacaoConteinerCSGOAPI(ValueError):
    """Representa dados inválidos na normalização de contêineres."""

def _obter_texto(
    valor: Any,
) -> str | None:
    """Normaliza um valor textual opcional."""

    if not isinstance(valor, str):
        return None

    texto = valor.strip()

    return texto or None

def _texto_normalizado(valor: Any) -> bool:
    return isinstance(valor, str) and valor == _obter_texto(valor)

def _validar_id_externo(valor: Any) -> str:
    if not _texto_normalizado(valor):
        raise ErroNormalizacaoConteinerCSGOAPI("Contêiner sem ID externo válido.")
    if len(valor) > 150:
        raise ErroNormalizacaoConteinerCSGOAPI(
            "ID externo do contêiner excede 150 caracteres."
        )
    return valor

def _validar_nome(valor: Any) -> str:
    if not _texto_normalizado(valor):
        raise ErroNormalizacaoConteinerCSGOAPI("Contêiner sem nome válido.")
    if len(valor) > 255:
        raise ErroNormalizacaoConteinerCSGOAPI(
            "Nome do contêiner excede 255 caracteres."
        )
    return valor

def _validar_tipo_conteiner(valor: Any) -> None:
    if valor is not None:
        if not _texto_normalizado(valor):
            raise ErroNormalizacaoConteinerCSGOAPI("Tipo do contêiner inválido.")
        if len(valor) > 100:
            raise ErroNormalizacaoConteinerCSGOAPI(
                "Tipo do contêiner excede 100 caracteres."
            )

def validar_campos_conteiner_csgo_api(conteiner: ConteinerCatalogoDTO) -> None:
    """Valida os atributos normalizados que independem do banco de dados."""
    
    _validar_id_externo(conteiner.id_externo)
    _validar_nome(conteiner.nome)
    _validar_tipo_conteiner(conteiner.tipo_conteiner)
    if conteiner.url_imagem is not None and not _texto_normalizado(
        conteiner.url_imagem
    ):
        raise ErroNormalizacaoConteinerCSGOAPI("Imagem do contêiner inválida.")

def normalizar_conteiner_csgo_api(
    registro: dict[str, Any],
) -> ConteinerCatalogoDTO:
    """Normaliza um contêiner fornecido pela CSGO-API."""

    if not isinstance(registro, dict):
        raise ErroNormalizacaoConteinerCSGOAPI("Registro de contêiner inválido.")

    id_externo = _validar_id_externo(_obter_texto(registro.get("id")))
    nome = _validar_nome(_obter_texto(registro.get("name")))
    tipo_conteiner = _obter_texto(registro.get("type"))
    _validar_tipo_conteiner(tipo_conteiner)
    url_imagem = _obter_texto(registro.get("image"))

    return ConteinerCatalogoDTO(
        fonte=FONTE_CSGO_API,
        id_externo=id_externo,
        nome=nome,
        item_catalogo_id=None,
        tipo_conteiner=tipo_conteiner,
        url_imagem=url_imagem,
    )