from dataclasses import FrozenInstanceError

import pytest

from skinexa.dto.catalogo.conteineres import (
    ConteinerCatalogoDTO,
    ConteinerComConteudosPreparadoDTO,
    ConteudoConteinerCatalogoDTO,
    ConteudoConteinerPreparadoDTO,
)

def test_criar_conteiner_catalogo_dto():
    """Testa a criação de um contêiner sem vínculo comercial."""

    conteiner = ConteinerCatalogoDTO(
        fonte="csgo_api",
        id_externo="crate-4001",
        nome="CS:GO Weapon Case",
    )

    assert conteiner.fonte == "csgo_api"
    assert conteiner.id_externo == "crate-4001"
    assert conteiner.nome == "CS:GO Weapon Case"

    assert conteiner.item_catalogo_id is None
    assert conteiner.tipo_conteiner is None
    assert conteiner.url_imagem is None

def test_criar_conteiner_catalogo_dto_com_opcionais():
    """Testa contêiner com associação comercial conhecida."""

    conteiner = ConteinerCatalogoDTO(
        fonte="csgo_api",
        id_externo="crate-4001",
        nome="CS:GO Weapon Case",
        item_catalogo_id=100,
        tipo_conteiner="Case",
        url_imagem="https://exemplo.com/caixa.png",
    )

    assert conteiner.item_catalogo_id == 100
    assert conteiner.tipo_conteiner == "Case"
    assert conteiner.url_imagem == "https://exemplo.com/caixa.png"

def test_criar_conteudo_conteiner_catalogo_dto():
    """Testa a criação de um conteúdo com campos obrigatórios."""

    conteudo = ConteudoConteinerCatalogoDTO(
        conteiner_catalogo_id=10,
        fonte="csgo_api",
        id_externo_conteudo="skin-2ca8cb95f31e",
        nome_conteudo="MP7 | Skulls",
        tipo_conteudo="contains",
    )

    assert conteudo.conteiner_catalogo_id == 10
    assert conteudo.fonte == "csgo_api"
    assert conteudo.id_externo_conteudo == "skin-2ca8cb95f31e"
    assert conteudo.nome_conteudo == "MP7 | Skulls"
    assert conteudo.tipo_conteudo == "contains"

    assert conteudo.raridade is None
    assert conteudo.indice_pintura is None
    assert conteudo.nome_fase is None
    assert conteudo.url_imagem is None

def test_criar_conteudo_conteiner_com_opcionais():
    """Testa conteúdo com dados complementares."""

    conteudo = ConteudoConteinerCatalogoDTO(
        conteiner_catalogo_id=10,
        fonte="csgo_api",
        id_externo_conteudo="skin-2ca8cb95f31e",
        nome_conteudo="MP7 | Skulls",
        tipo_conteudo="contains",
        raridade="Mil-Spec Grade",
        indice_pintura=11,
        nome_fase="Phase 1",
        url_imagem="https://exemplo.com/mp7.png",
    )

    assert conteudo.raridade == "Mil-Spec Grade"
    assert conteudo.indice_pintura == 11
    assert conteudo.nome_fase == "Phase 1"
    assert conteudo.url_imagem == "https://exemplo.com/mp7.png"

@pytest.mark.parametrize(
    "classe, argumentos, atributo",
    [
        (
            ConteinerCatalogoDTO,
            {
                "fonte": "csgo_api",
                "id_externo": "crate-4001",
                "nome": "CS:GO Weapon Case",
            },
            "fonte",
        ),
        (
            ConteudoConteinerCatalogoDTO,
            {
                "conteiner_catalogo_id": 10,
                "fonte": "csgo_api",
                "id_externo_conteudo": "skin-test",
                "nome_conteudo": "Item de teste",
                "tipo_conteudo": "contains",
            },
            "fonte",
        ),
    ],
)

def test_dtos_conteineres_sao_imutaveis(
    classe,
    argumentos,
    atributo,
):
    """Verifica que os atributos dos DTOs são imutáveis."""

    dto = classe(**argumentos)

    with pytest.raises(FrozenInstanceError):
        setattr(dto, atributo, "outra_fonte")

@pytest.mark.parametrize(
    "classe, argumentos",
    [
        (
            ConteinerCatalogoDTO,
            {
                "fonte": "csgo_api",
                "id_externo": "crate-4001",
                "nome": "CS:GO Weapon Case",
            },
        ),
        (
            ConteudoConteinerCatalogoDTO,
            {
                "conteiner_catalogo_id": 10,
                "fonte": "csgo_api",
                "id_externo_conteudo": "skin-test",
                "nome_conteudo": "Item de teste",
                "tipo_conteudo": "contains",
            },
        ),
    ],
)

def test_dtos_conteineres_utilizam_slots(
    classe,
    argumentos,
):
    """Verifica que os DTOs não possuem dicionário de instância."""

    dto = classe(**argumentos)

    assert not hasattr(dto, "__dict__")

def test_dtos_preparados_preservam_identidade_e_imutabilidade():
    """Mantém os DTOs preparados imutáveis, com slots e agrupados em uma tupla."""
    
    conteiner = ConteinerCatalogoDTO("csgo_api", "crate-1", "Caixa")
    conteudo = ConteudoConteinerPreparadoDTO(
        "csgo_api", "skin-1", "Skin", "contains", indice_pintura=0
    )
    grupo = ConteinerComConteudosPreparadoDTO(conteiner, (conteudo,))

    assert grupo.conteiner is conteiner
    assert grupo.conteudos[0] is conteudo
    assert conteudo.indice_pintura == 0
    assert not hasattr(conteudo, "__dict__")
    assert not hasattr(grupo, "__dict__")
    with pytest.raises(FrozenInstanceError):
        conteudo.indice_pintura = 1
    with pytest.raises(FrozenInstanceError):
        grupo.conteudos = ()