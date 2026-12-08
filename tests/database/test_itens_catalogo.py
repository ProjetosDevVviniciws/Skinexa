import pytest

from unittest.mock import Mock

from skinexa.dto.catalogo.importacao import (
    ItemImportacaoCatalogoDTO,
)

from skinexa.database.queries.itens_catalogo import (
    bloquear_itens_catalogo_por_skin_ids,
    buscar_sugestoes_itens_catalogo,
    contar_itens_catalogo,
    listar_itens_catalogo,
    obter_item_catalogo_por_id,
    obter_item_catalogo_por_nome_mercado,
    obter_itens_catalogo_ids_por_nomes_mercado,
    obter_itens_catalogo_ids_por_skin_ids,
    resolver_itens_catalogo_por_skin_ids_com_bloqueio,
    _obter_ordenacao_catalogo,
    inserir_ou_atualizar_item_catalogo_importacao,
    pesquisar_itens_catalogo_por_nome,
    filtrar_itens_catalogo,
)

def criar_registro_item_catalogo(
    *,
    item_id: int = 1,
    nome_mercado: str = "AK-47 | Redline (Field-Tested)",
    nome_exibicao: str = "AK-47 | Redline",
) -> Mock:
    """Cria um registro simulado de item do catálogo."""

    registro = Mock()

    registro._mapping = {
        "id": item_id,
        "app_id": 730,
        "nome_mercado": nome_mercado,
        "nome_exibicao": nome_exibicao,
        "tipo_item": "skin",
        "nome_arma": "AK-47",
        "nome_acabamento": "Redline",
        "estado_exterior": "Field-Tested",
        "raridade": "Classified",
        "qualidade": None,
        "colecao": "The Phoenix Collection",
        "descricao": None,
        "indice_pintura": 282,
        "float_minimo": None,
        "float_maximo": None,
        "variante_stattrak": 0,
        "variante_souvenir": 0,
        "comercializavel": 1,
        "mercadoria_generica": 0,
        "steam_class_id": None,
        "steam_instance_id": None,
        "url_icone": None,
        "url_icone_grande": None,
        "tags": None,
        "metadados_origem": None,
        "criado_em": None,
        "atualizado_em": None,
    }

    return registro

def test_obter_item_catalogo_por_id():
    """Testa a obtenção de um item pelo ID."""

    conexao = Mock()

    registro = criar_registro_item_catalogo()

    resultado_execute = Mock()
    resultado_execute.mappings.return_value.first.return_value = (
        registro._mapping
    )

    conexao.execute.return_value = resultado_execute

    resultado = obter_item_catalogo_por_id(
        conexao,
        1,
    )

    assert resultado == registro._mapping

    conexao.execute.assert_called_once()

def test_obter_item_catalogo_por_id_inexistente():
    """Testa a busca por um ID inexistente."""

    conexao = Mock()

    resultado_execute = Mock()
    resultado_execute.mappings.return_value.first.return_value = None

    conexao.execute.return_value = resultado_execute

    resultado = obter_item_catalogo_por_id(
        conexao,
        999,
    )

    assert resultado is None

    conexao.execute.assert_called_once()

def test_obter_item_catalogo_por_id_invalido():
    """Não consulta o banco quando o ID é inválido."""

    conexao = Mock()

    resultado = obter_item_catalogo_por_id(
        conexao,
        0,
    )

    assert resultado is None

    conexao.execute.assert_not_called()

def test_obter_item_catalogo_por_nome_mercado():
    """Testa a obtenção pelo nome de mercado."""

    conexao = Mock()

    registro = criar_registro_item_catalogo()

    resultado_execute = Mock()
    resultado_execute.mappings.return_value.first.return_value = (
        registro._mapping
    )

    conexao.execute.return_value = resultado_execute

    resultado = obter_item_catalogo_por_nome_mercado(
        conexao,
        app_id=730,
        nome_mercado="AK-47 | Redline (Field-Tested)",
    )

    assert resultado == registro._mapping

    conexao.execute.assert_called_once()

def test_obter_item_catalogo_por_nome_mercado_inexistente():
    """Testa a busca por um nome de mercado inexistente."""

    conexao = Mock()

    resultado_execute = Mock()
    resultado_execute.mappings.return_value.first.return_value = None

    conexao.execute.return_value = resultado_execute

    resultado = obter_item_catalogo_por_nome_mercado(
        conexao,
        app_id=730,
        nome_mercado="Item inexistente",
    )

    assert resultado is None

    conexao.execute.assert_called_once()

def test_obter_item_catalogo_por_nome_mercado_remove_espacos():
    """Testa a normalização do nome antes da consulta."""

    conexao = Mock()

    resultado_execute = Mock()
    resultado_execute.mappings.return_value.first.return_value = None

    conexao.execute.return_value = resultado_execute

    obter_item_catalogo_por_nome_mercado(
        conexao,
        app_id=730,
        nome_mercado="  AK-47 | Redline (Field-Tested)  ",
    )

    argumentos = conexao.execute.call_args
    parametros = argumentos.args[1]

    assert parametros == {
        "app_id": 730,
        "nome_mercado": "AK-47 | Redline (Field-Tested)",
    }


def test_obter_item_catalogo_por_nome_mercado_invalido():
    """Não consulta o banco quando o nome é vazio."""

    conexao = Mock()

    resultado = obter_item_catalogo_por_nome_mercado(
        conexao,
        app_id=730,
        nome_mercado="   ",
    )

    assert resultado is None

    conexao.execute.assert_not_called()


def test_obter_item_catalogo_por_app_id_invalido():
    """Não consulta o banco quando o app_id é inválido."""

    conexao = Mock()

    resultado = obter_item_catalogo_por_nome_mercado(
        conexao,
        app_id=0,
        nome_mercado="AK-47 | Redline (Field-Tested)",
    )

    assert resultado is None

    conexao.execute.assert_not_called()


def test_obter_itens_catalogo_ids_por_nomes_mercado():
    """Testa busca em lote dos IDs dos itens."""

    conexao = Mock()

    registro_1 = Mock()
    registro_1.id = 15
    registro_1.nome_mercado = (
        "AK-47 | Redline (Field-Tested)"
    )

    registro_2 = Mock()
    registro_2.id = 20
    registro_2.nome_mercado = (
        "AWP | Asiimov (Field-Tested)"
    )

    conexao.execute.return_value = [
        registro_1,
        registro_2,
    ]

    resultado = obter_itens_catalogo_ids_por_nomes_mercado(
        conexao,
        {
            "AK-47 | Redline (Field-Tested)",
            "AWP | Asiimov (Field-Tested)",
        },
    )

    assert resultado == {
        "AK-47 | Redline (Field-Tested)": 15,
        "AWP | Asiimov (Field-Tested)": 20,
    }

    conexao.execute.assert_called_once()


def test_obter_itens_catalogo_ids_envia_app_id():
    """Testa o app_id enviado na busca em lote."""

    conexao = Mock()
    conexao.execute.return_value = []

    obter_itens_catalogo_ids_por_nomes_mercado(
        conexao,
        {
            "AK-47 | Redline (Field-Tested)",
        },
        app_id=730,
    )

    argumentos = conexao.execute.call_args
    parametros = argumentos.args[1]

    assert parametros["app_id"] == 730
    assert parametros["nomes_mercado"] == (
        "AK-47 | Redline (Field-Tested)",
    )


def test_obter_itens_catalogo_ids_com_conjunto_vazio():
    """Não consulta o banco quando não existem nomes."""

    conexao = Mock()

    resultado = obter_itens_catalogo_ids_por_nomes_mercado(
        conexao,
        set(),
    )

    assert resultado == {}

    conexao.execute.assert_not_called()

def test_listar_itens_catalogo():
    """Testa a listagem paginada do catálogo."""

    conexao = Mock()

    registro_1 = criar_registro_item_catalogo(
        item_id=1,
        nome_mercado="AK-47 | Redline (Field-Tested)",
        nome_exibicao="AK-47 | Redline",
    )

    registro_2 = criar_registro_item_catalogo(
        item_id=2,
        nome_mercado="AWP | Asiimov (Field-Tested)",
        nome_exibicao="AWP | Asiimov",
    )

    conexao.execute.return_value = [
        registro_1,
        registro_2,
    ]

    resultado = listar_itens_catalogo(
        conexao,
        limite=20,
        deslocamento=0,
    )

    assert resultado == [
        registro_1._mapping,
        registro_2._mapping,
    ]

    conexao.execute.assert_called_once()

def test_listar_itens_catalogo_sem_resultados():
    """Testa a listagem de um catálogo sem resultados."""

    conexao = Mock()

    conexao.execute.return_value = []

    resultado = listar_itens_catalogo(
        conexao,
        limite=20,
        deslocamento=0,
    )

    assert resultado == []

    conexao.execute.assert_called_once()

def test_listar_itens_catalogo_envia_paginacao_correta():
    """Testa os parâmetros de paginação enviados ao banco."""

    conexao = Mock()

    conexao.execute.return_value = []

    listar_itens_catalogo(
        conexao,
        limite=25,
        deslocamento=50,
    )

    argumentos = conexao.execute.call_args

    parametros = argumentos.args[1]

    assert parametros == {
        "limite": 25,
        "deslocamento": 50,
    }

def test_listar_itens_catalogo_com_limite_invalido():
    """Testa erro para limite menor que um."""

    conexao = Mock()

    with pytest.raises(
        ValueError,
        match="O limite deve ser maior que zero.",
    ):
        listar_itens_catalogo(
            conexao,
            limite=0,
            deslocamento=0,
        )

    conexao.execute.assert_not_called()


def test_listar_itens_catalogo_com_deslocamento_invalido():
    """Testa erro para deslocamento negativo."""

    conexao = Mock()

    with pytest.raises(
        ValueError,
        match="O deslocamento não pode ser negativo.",
    ):
        listar_itens_catalogo(
            conexao,
            limite=20,
            deslocamento=-1,
        )

    conexao.execute.assert_not_called()

def test_contar_itens_catalogo():
    """Testa a contagem total de itens do catálogo."""

    conexao = Mock()

    resultado_execute = Mock()
    resultado_execute.scalar_one.return_value = 150

    conexao.execute.return_value = resultado_execute

    resultado = contar_itens_catalogo(
        conexao,
    )

    assert resultado == 150

    conexao.execute.assert_called_once()

def test_pesquisar_itens_catalogo_por_nome():
    """Testa pesquisa textual no catálogo."""

    conexao = Mock()

    registro_1 = criar_registro_item_catalogo(
        item_id=1,
        nome_mercado="AK-47 | Redline (Field-Tested)",
        nome_exibicao="AK-47 | Redline",
    )

    registro_2 = criar_registro_item_catalogo(
        item_id=2,
        nome_mercado="AK-47 | Redline (Minimal Wear)",
        nome_exibicao="AK-47 | Redline",
    )

    conexao.execute.return_value = [
        registro_1,
        registro_2,
    ]

    resultado = pesquisar_itens_catalogo_por_nome(
        conexao,
        termo="Redline",
        limite=20,
        deslocamento=0,
    )

    assert resultado == [
        registro_1._mapping,
        registro_2._mapping,
    ]

    conexao.execute.assert_called_once()

def test_pesquisar_itens_catalogo_por_nome_envia_parametros_corretos():
    """Testa os parâmetros enviados na pesquisa."""

    conexao = Mock()

    conexao.execute.return_value = []

    pesquisar_itens_catalogo_por_nome(
        conexao,
        termo="Redline",
        limite=25,
        deslocamento=50,
    )

    argumentos = conexao.execute.call_args

    parametros = argumentos.args[1]

    assert parametros == {
        "termo": "%Redline%",
        "limite": 25,
        "deslocamento": 50,
    }
    
def test_pesquisar_itens_catalogo_por_nome_remove_espacos():
    """Testa remoção de espaços do termo de pesquisa."""

    conexao = Mock()

    conexao.execute.return_value = []

    pesquisar_itens_catalogo_por_nome(
        conexao,
        termo="  Redline  ",
        limite=20,
        deslocamento=0,
    )

    argumentos = conexao.execute.call_args

    parametros = argumentos.args[1]

    assert parametros["termo"] == "%Redline%"
    
def test_pesquisar_itens_catalogo_por_nome_com_termo_vazio():
    """Não consulta o banco quando o termo está vazio."""

    conexao = Mock()

    resultado = pesquisar_itens_catalogo_por_nome(
        conexao,
        termo="   ",
        limite=20,
        deslocamento=0,
    )

    assert resultado == []

    conexao.execute.assert_not_called()

def test_pesquisar_itens_catalogo_por_nome_sem_resultados():
    """Testa pesquisa sem itens encontrados."""

    conexao = Mock()

    conexao.execute.return_value = []

    resultado = pesquisar_itens_catalogo_por_nome(
        conexao,
        termo="Item inexistente",
        limite=20,
        deslocamento=0,
    )

    assert resultado == []

    conexao.execute.assert_called_once()
    
def test_pesquisar_itens_catalogo_por_nome_com_limite_invalido():
    """Testa pesquisa com limite inválido."""

    conexao = Mock()

    with pytest.raises(
        ValueError,
        match="O limite deve ser maior que zero.",
    ):
        pesquisar_itens_catalogo_por_nome(
            conexao,
            termo="Redline",
            limite=0,
            deslocamento=0,
        )

    conexao.execute.assert_not_called()

def test_pesquisar_itens_catalogo_por_nome_com_deslocamento_invalido():
    """Testa pesquisa com deslocamento inválido."""

    conexao = Mock()

    with pytest.raises(
        ValueError,
        match=(
            "O deslocamento não pode ser negativo."
        ),
    ):
        pesquisar_itens_catalogo_por_nome(
            conexao,
            termo="Redline",
            limite=20,
            deslocamento=-1,
        )

    conexao.execute.assert_not_called()
    
def test_buscar_sugestoes_itens_catalogo():
    """Testa a busca de sugestões para autocomplete."""

    conexao = Mock()

    registro_1 = Mock()
    registro_1._mapping = {
        "id": 1,
        "nome_mercado": (
            "AK-47 | Redline (Field-Tested)"
        ),
        "nome_exibicao": "AK-47 | Redline",
        "tipo_item": "skin",
        "url_icone": "icone-1",
    }

    registro_2 = Mock()
    registro_2._mapping = {
        "id": 2,
        "nome_mercado": (
            "AK-47 | Redline (Minimal Wear)"
        ),
        "nome_exibicao": "AK-47 | Redline",
        "tipo_item": "skin",
        "url_icone": "icone-2",
    }

    conexao.execute.return_value = [
        registro_1,
        registro_2,
    ]

    resultado = buscar_sugestoes_itens_catalogo(
        conexao,
        termo="Redline",
    )

    assert resultado == [
        registro_1._mapping,
        registro_2._mapping,
    ]

    conexao.execute.assert_called_once()
    
def test_buscar_sugestoes_itens_catalogo_envia_parametros():
    """Testa os parâmetros enviados ao autocomplete."""

    conexao = Mock()
    conexao.execute.return_value = []

    buscar_sugestoes_itens_catalogo(
        conexao,
        termo="Redline",
        limite=8,
    )

    parametros = conexao.execute.call_args.args[1]

    assert parametros == {
        "termo": "%Redline%",
        "prefixo": "Redline%",
        "limite": 8,
    }
    
def test_buscar_sugestoes_itens_catalogo_remove_espacos():
    """Testa a normalização do termo do autocomplete."""

    conexao = Mock()
    conexao.execute.return_value = []

    buscar_sugestoes_itens_catalogo(
        conexao,
        termo="  Redline  ",
    )

    parametros = conexao.execute.call_args.args[1]

    assert parametros["termo"] == "%Redline%"
    assert parametros["prefixo"] == "Redline%"
    
def test_buscar_sugestoes_itens_catalogo_com_termo_curto():
    """Não pesquisa quando o termo possui menos de dois caracteres."""

    conexao = Mock()

    resultado = buscar_sugestoes_itens_catalogo(
        conexao,
        termo="R",
    )

    assert resultado == []

    conexao.execute.assert_not_called()
    
def test_buscar_sugestoes_itens_catalogo_com_termo_vazio():
    """Não pesquisa quando o termo está vazio."""

    conexao = Mock()

    resultado = buscar_sugestoes_itens_catalogo(
        conexao,
        termo="   ",
    )

    assert resultado == []

    conexao.execute.assert_not_called()
    
def test_buscar_sugestoes_itens_catalogo_sem_resultados():
    """Testa autocomplete sem sugestões."""

    conexao = Mock()
    conexao.execute.return_value = []

    resultado = buscar_sugestoes_itens_catalogo(
        conexao,
        termo="Inexistente",
    )

    assert resultado == []

    conexao.execute.assert_called_once()
    
def test_buscar_sugestoes_itens_catalogo_com_limite_invalido():
    """Testa autocomplete com limite inválido."""

    conexao = Mock()

    with pytest.raises(
        ValueError,
        match="O limite deve ser maior que zero.",
    ):
        buscar_sugestoes_itens_catalogo(
            conexao,
            termo="Redline",
            limite=0,
        )

    conexao.execute.assert_not_called()
    
def test_filtrar_itens_catalogo_sem_filtros():
    """Testa listagem quando nenhum filtro é informado."""

    conexao = Mock()

    registro = criar_registro_item_catalogo()

    conexao.execute.return_value = [
        registro,
    ]

    resultado = filtrar_itens_catalogo(
        conexao,
    )

    assert resultado == [
        registro._mapping,
    ]

    argumentos = conexao.execute.call_args
    parametros = argumentos.args[1]

    assert parametros == {
        "limite": 20,
        "deslocamento": 0,
    }
    
def test_filtrar_itens_catalogo_com_filtros():
    """Testa filtros combinados do catálogo."""

    conexao = Mock()

    conexao.execute.return_value = []

    filtrar_itens_catalogo(
        conexao,
        tipo_item="skin",
        nome_arma="AK-47",
        nome_acabamento="Redline",
        estado_exterior="Field-Tested",
        raridade="Classified",
        colecao="The Phoenix Collection",
        variante_stattrak=True,
        variante_souvenir=False,
        limite=25,
        deslocamento=50,
    )

    argumentos = conexao.execute.call_args
    parametros = argumentos.args[1]

    assert parametros == {
        "tipo_item": "skin",
        "nome_arma": "AK-47",
        "nome_acabamento": "Redline",
        "estado_exterior": "Field-Tested",
        "raridade": "Classified",
        "colecao": "The Phoenix Collection",
        "variante_stattrak": True,
        "variante_souvenir": False,
        "limite": 25,
        "deslocamento": 50,
    }
    
def test_filtrar_itens_catalogo_remove_espacos():
    """Testa normalização dos filtros textuais."""

    conexao = Mock()

    conexao.execute.return_value = []

    filtrar_itens_catalogo(
        conexao,
        tipo_item="  skin  ",
        nome_arma="  AK-47  ",
        nome_acabamento="  Redline  ",
        estado_exterior="  Field-Tested  ",
        raridade="  Classified  ",
        colecao="  The Phoenix Collection  ",
    )

    argumentos = conexao.execute.call_args
    parametros = argumentos.args[1]

    assert parametros["tipo_item"] == "skin"
    assert parametros["nome_arma"] == "AK-47"
    assert parametros["estado_exterior"] == (
        "Field-Tested"
    )
    assert parametros["raridade"] == (
        "Classified"
    )
    assert parametros["nome_acabamento"] == "Redline"
    assert parametros["colecao"] == (
        "The Phoenix Collection"
    )
    
def test_filtrar_itens_catalogo_ignora_filtros_vazios():
    """Ignora filtros textuais contendo apenas espaços."""

    conexao = Mock()

    conexao.execute.return_value = []

    filtrar_itens_catalogo(
        conexao,
        tipo_item="   ",
        nome_arma="   ",
        nome_acabamento="   ",
        estado_exterior="   ",
        raridade="   ",
        colecao="   ",
    )

    argumentos = conexao.execute.call_args
    parametros = argumentos.args[1]

    assert parametros == {
        "limite": 20,
        "deslocamento": 0,
    }
    
def test_filtrar_itens_catalogo_com_limite_invalido():
    """Testa filtro com limite inválido."""

    conexao = Mock()

    with pytest.raises(
        ValueError,
        match="O limite deve ser maior que zero.",
    ):
        filtrar_itens_catalogo(
            conexao,
            limite=0,
        )

    conexao.execute.assert_not_called()

def test_filtrar_itens_catalogo_com_deslocamento_invalido():
    """Testa filtro com deslocamento inválido."""

    conexao = Mock()

    with pytest.raises(
        ValueError,
        match="O deslocamento não pode ser negativo.",
    ):
        filtrar_itens_catalogo(
            conexao,
            deslocamento=-1,
        )

    conexao.execute.assert_not_called()
    
def test_filtrar_itens_catalogo_preserva_filtros_booleanos_false():
    """Testa filtros booleanos definidos explicitamente como False."""

    conexao = Mock()

    conexao.execute.return_value = []

    filtrar_itens_catalogo(
        conexao,
        variante_stattrak=False,
        variante_souvenir=False,
    )

    argumentos = conexao.execute.call_args
    parametros = argumentos.args[1]

    assert parametros["variante_stattrak"] is False
    assert parametros["variante_souvenir"] is False
    
def test_obter_ordenacao_catalogo():
    """Testa as ordenações permitidas do catálogo."""

    assert (
        _obter_ordenacao_catalogo("nome_asc")
        == "nome_exibicao ASC, id ASC"
    )

    assert (
        _obter_ordenacao_catalogo("nome_desc")
        == "nome_exibicao DESC, id DESC"
    )

    assert (
        _obter_ordenacao_catalogo("mais_recentes")
        == "criado_em DESC, id DESC"
    )

    assert (
        _obter_ordenacao_catalogo("mais_antigos")
        == "criado_em ASC, id ASC"
    )
    
def test_obter_ordenacao_catalogo_invalida():
    """Rejeita uma ordenação não permitida."""

    with pytest.raises(
        ValueError,
        match="Ordenação de catálogo inválida.",
    ):
        _obter_ordenacao_catalogo(
            "DROP TABLE itens_catalogo",
        )
        
def test_listar_itens_catalogo_com_ordenacao():
    """Testa ordenação configurável da listagem."""

    conexao = Mock()

    conexao.execute.return_value = []

    listar_itens_catalogo(
        conexao,
        limite=20,
        deslocamento=0,
        ordenacao="mais_recentes",
    )

    argumentos = conexao.execute.call_args

    consulta = str(
        argumentos.args[0]
    )

    parametros = argumentos.args[1]

    assert "criado_em DESC, id DESC" in consulta

    assert parametros == {
        "limite": 20,
        "deslocamento": 0,
    }
    
def test_filtrar_itens_catalogo_com_ordenacao():
    """Testa ordenação na filtragem do catálogo."""

    conexao = Mock()

    conexao.execute.return_value = []

    filtrar_itens_catalogo(
        conexao,
        tipo_item="skin",
        ordenacao="nome_desc",
    )

    consulta = str(
        conexao.execute.call_args.args[0]
    )

    parametros = (
        conexao.execute.call_args.args[1]
    )

    assert "nome_exibicao DESC, id DESC" in consulta
    assert parametros["tipo_item"] == "skin"
    
def test_listar_itens_catalogo_com_ordenacao_padrao():
    """Testa ordenação padrão da listagem."""

    conexao = Mock()

    conexao.execute.return_value = []

    listar_itens_catalogo(
        conexao,
        limite=20,
        deslocamento=0,
    )

    consulta = str(
        conexao.execute.call_args.args[0]
    )

    assert "nome_exibicao ASC, id ASC" in consulta

def test_importacao_retorna_id_do_item():
    """Testa o retorno do identificador interno do item importado."""

    conexao = Mock()

    resultado_execute = Mock()
    resultado_execute.lastrowid = 35

    conexao.execute.return_value = resultado_execute

    item = ItemImportacaoCatalogoDTO(
        app_id=730,
        nome_mercado="AK-47 | Redline (Field-Tested)",
        nome_exibicao="AK-47 | Redline (Field-Tested)",
        tipo_item="Rifle",
        nome_arma="AK-47",
        nome_acabamento="Redline",
        estado_exterior="Field-Tested",
    )

    resultado = inserir_ou_atualizar_item_catalogo_importacao(
        conexao,
        item,
    )

    assert resultado == 35

    conexao.execute.assert_called_once()

def test_importacao_nao_persiste_paint_index_comercial():
    """Testa que o paint index não é persistido no item comercial."""

    conexao = Mock()

    resultado_execute = Mock()
    resultado_execute.lastrowid = 35

    conexao.execute.return_value = resultado_execute

    item = ItemImportacaoCatalogoDTO(
        app_id=730,
        nome_mercado="AK-47 | Redline (Field-Tested)",
        nome_exibicao="AK-47 | Redline (Field-Tested)",
        tipo_item="Rifle",
        indice_pintura=282,
    )

    inserir_ou_atualizar_item_catalogo_importacao(
        conexao,
        item,
    )

    argumentos = conexao.execute.call_args
    parametros = argumentos.args[1]

    assert parametros["indice_pintura"] is None

    conexao.execute.assert_called_once()

def test_importacao_rejeita_app_id_invalido():
    """Testa a rejeição de um item com app_id inválido."""

    conexao = Mock()

    item = ItemImportacaoCatalogoDTO(
        app_id=0,
        nome_mercado="AK-47 | Redline (Field-Tested)",
        nome_exibicao="AK-47 | Redline (Field-Tested)",
        tipo_item="Rifle",
    )

    with pytest.raises(
        ValueError,
        match="app_id",
    ):
        inserir_ou_atualizar_item_catalogo_importacao(
            conexao,
            item,
        )

    conexao.execute.assert_not_called()

def test_importacao_rejeita_nome_mercado_vazio():
    """Testa a rejeição de um item sem nome de mercado válido."""

    conexao = Mock()

    item = ItemImportacaoCatalogoDTO(
        app_id=730,
        nome_mercado="   ",
        nome_exibicao="AK-47 | Redline",
        tipo_item="Rifle",
    )

    with pytest.raises(
        ValueError,
        match="nome de mercado",
    ):
        inserir_ou_atualizar_item_catalogo_importacao(
            conexao,
            item,
        )

    conexao.execute.assert_not_called()

def test_importacao_rejeita_nome_exibicao_vazio():
    """Testa a rejeição de um item sem nome de exibição válido."""

    conexao = Mock()

    item = ItemImportacaoCatalogoDTO(
        app_id=730,
        nome_mercado="AK-47 | Redline (Field-Tested)",
        nome_exibicao="   ",
        tipo_item="Rifle",
    )

    with pytest.raises(
        ValueError,
        match="nome de exibição",
    ):
        inserir_ou_atualizar_item_catalogo_importacao(
            conexao,
            item,
        )

    conexao.execute.assert_not_called()

def test_importacao_rejeita_tipo_item_vazio():
    """Testa a rejeição de um item sem tipo comercial válido."""

    conexao = Mock()

    item = ItemImportacaoCatalogoDTO(
        app_id=730,
        nome_mercado="AK-47 | Redline (Field-Tested)",
        nome_exibicao="AK-47 | Redline (Field-Tested)",
        tipo_item="   ",
    )

    with pytest.raises(
        ValueError,
        match="tipo do item",
    ):
        inserir_ou_atualizar_item_catalogo_importacao(
            conexao,
            item,
        )

    conexao.execute.assert_not_called()

def test_importacao_rejeita_id_nao_retornado():
    """Testa a falha quando a persistência não retorna um ID válido."""

    conexao = Mock()

    resultado_execute = Mock()
    resultado_execute.lastrowid = None

    conexao.execute.return_value = resultado_execute

    item = ItemImportacaoCatalogoDTO(
        app_id=730,
        nome_mercado="AK-47 | Redline (Field-Tested)",
        nome_exibicao="AK-47 | Redline (Field-Tested)",
        tipo_item="Rifle",
    )

    with pytest.raises(
        RuntimeError,
        match="ID do item importado",
    ):
        inserir_ou_atualizar_item_catalogo_importacao(
            conexao,
            item,
        )

    conexao.execute.assert_called_once()

def test_importacao_serializa_metadados_json():
    """Testa a serialização dos metadados antes da persistência."""

    conexao = Mock()

    resultado_execute = Mock()
    resultado_execute.lastrowid = 35

    conexao.execute.return_value = resultado_execute

    item = ItemImportacaoCatalogoDTO(
        app_id=730,
        nome_mercado="AK-47 | Redline (Field-Tested)",
        nome_exibicao="AK-47 | Redline (Field-Tested)",
        tipo_item="Rifle",
        metadados_origem={
            "fonte": "csgo_api",
            "id_externo": "skin-teste",
        },
    )

    inserir_ou_atualizar_item_catalogo_importacao(
        conexao,
        item,
    )

    argumentos = conexao.execute.call_args
    parametros = argumentos.args[1]

    assert parametros["metadados_origem"] == (
        '{"fonte": "csgo_api", "id_externo": "skin-teste"}'
    )

    conexao.execute.assert_called_once()
    
def test_importacao_utiliza_upsert_mysql():
    """Testa a utilização de upsert para evitar itens duplicados."""

    conexao = Mock()

    resultado_execute = Mock()
    resultado_execute.lastrowid = 35

    conexao.execute.return_value = resultado_execute

    item = ItemImportacaoCatalogoDTO(
        app_id=730,
        nome_mercado="AK-47 | Redline (Field-Tested)",
        nome_exibicao="AK-47 | Redline (Field-Tested)",
        tipo_item="Rifle",
    )

    inserir_ou_atualizar_item_catalogo_importacao(
        conexao,
        item,
    )

    argumentos = conexao.execute.call_args

    consulta = str(
        argumentos.args[0]
    )

    assert "ON DUPLICATE KEY UPDATE" in consulta
    assert "LAST_INSERT_ID(id)" in consulta

    conexao.execute.assert_called_once()
    
def test_obter_itens_catalogo_ids_por_skin_ids():
    """Resolve múltiplos itens comerciais por skin_id."""

    conexao = Mock()

    conexao.execute.return_value.mappings.return_value = [
        {"id": 100, "skin_id": "skin-ak47"},
        {"id": 101, "skin_id": "skin-ak47"},
        {"id": 200, "skin_id": "skin-awp"},
    ]

    resultado = obter_itens_catalogo_ids_por_skin_ids(
        conexao,
        {"skin-ak47", "skin-awp"},
    )

    assert resultado == {
        "skin-ak47": [100, 101],
        "skin-awp": [200],
    }

    parametros = conexao.execute.call_args.args[1]

    assert parametros["app_id"] == 730
    assert parametros["fonte"] == "csgo_api"
    assert set(parametros["skin_ids"]) == {
        "skin-ak47",
        "skin-awp",
    }

def test_obter_itens_por_skin_ids_sem_correspondencia():
    """Retorna dicionário vazio quando não encontra itens."""

    conexao = Mock()

    conexao.execute.return_value.mappings.return_value = []

    resultado = obter_itens_catalogo_ids_por_skin_ids(
        conexao,
        {"skin-inexistente"},
    )

    assert resultado == {}

def test_obter_itens_por_skin_ids_lista_vazia():
    """Não consulta o banco quando não há identificadores."""

    conexao = Mock()

    resultado = obter_itens_catalogo_ids_por_skin_ids(
        conexao,
        set(),
    )

    assert resultado == {}

    conexao.execute.assert_not_called()

def test_obter_itens_por_skin_ids_normaliza_identificadores():
    """Remove espaços e ignora identificadores vazios."""

    conexao = Mock()

    conexao.execute.return_value.mappings.return_value = [
        {"id": 100, "skin_id": "skin-ak47"},
    ]

    resultado = obter_itens_catalogo_ids_por_skin_ids(
        conexao,
        {"  skin-ak47  ", "skin-ak47", "   "},
    )

    assert resultado == {
        "skin-ak47": [100],
    }

    parametros = conexao.execute.call_args.args[1]

    assert parametros["skin_ids"] == ("skin-ak47",)

def test_obter_itens_por_skin_ids_remove_duplicacoes():
    """Remove IDs repetidos e ordena os resultados."""

    conexao = Mock()

    conexao.execute.return_value.mappings.return_value = [
        {"id": 103, "skin_id": "skin-ak47"},
        {"id": 100, "skin_id": "skin-ak47"},
        {"id": 103, "skin_id": "skin-ak47"},
        {"id": 101, "skin_id": "skin-ak47"},
    ]

    resultado = obter_itens_catalogo_ids_por_skin_ids(
        conexao,
        {"skin-ak47"},
    )

    assert resultado == {
        "skin-ak47": [100, 101, 103],
    }

@pytest.mark.parametrize(
    "app_id",
    [0, -1],
)

def test_obter_itens_por_skin_ids_rejeita_app_id_invalido(
    app_id,
):
    """Rejeita identificadores inválidos de aplicativo."""

    conexao = Mock()

    with pytest.raises(
        ValueError,
        match="O app_id deve ser maior que zero",
    ):
        obter_itens_catalogo_ids_por_skin_ids(
            conexao,
            {"skin-ak47"},
            app_id=app_id,
        )

    conexao.execute.assert_not_called()

def test_obter_itens_por_skin_ids_rejeita_tipo_invalido():
    """Rejeita identificadores externos não textuais."""
    
    conexao = Mock()

    with pytest.raises(
        ValueError,
        match="Todos os skin_ids devem ser strings",
    ):
        obter_itens_catalogo_ids_por_skin_ids(
            conexao,
            {"skin-ak47", 123},
        )

    conexao.execute.assert_not_called()

def test_obter_itens_por_skin_ids_rejeita_id_comercial_invalido():
    """Rejeita IDs comerciais inválidos retornados pela consulta."""

    conexao = Mock()

    conexao.execute.return_value.mappings.return_value = [
        {"id": 0, "skin_id": "skin-ak47"},
    ]

    with pytest.raises(
        RuntimeError,
        match="ID comercial inválido",
    ):
        obter_itens_catalogo_ids_por_skin_ids(
            conexao,
            {"skin-ak47"},
        )

def test_obter_itens_por_skin_ids_utiliza_colunas_geradas_e_parametros():
    """
    Verifica o uso das colunas geradas e dos parâmetros
    na resolução dos itens comerciais por skin_id.
    """

    conexao = Mock()

    conexao.execute.return_value.mappings.return_value = []

    obter_itens_catalogo_ids_por_skin_ids(
        conexao,
        {"skin-ak47"},
    )

    conexao.execute.assert_called_once()

    consulta = conexao.execute.call_args.args[0]
    parametros = conexao.execute.call_args.args[1]

    sql = str(consulta)

    assert "FROM itens_catalogo" in sql

    assert "skin_id_origem AS skin_id" in sql

    assert "app_id = :app_id" in sql
    assert "fonte_origem = :fonte" in sql
    assert "skin_id_origem IN" in sql

    assert "JSON_VALID" not in sql
    assert "JSON_EXTRACT" not in sql
    assert "JSON_UNQUOTE" not in sql

    assert "IN (__[POSTCOMPILE_skin_ids])" in sql

    assert "skin_ids" in consulta._bindparams

    assert (
        consulta._bindparams["skin_ids"].expanding
        is True
    )

    assert parametros == {
        "app_id": 730,
        "fonte": "csgo_api",
        "skin_ids": ("skin-ak47",),
    }
    
def test_bloquear_itens_por_skin_ids():
    """Retorna os IDs comerciais de todas as variantes das skins solicitadas."""

    conexao = Mock()
    conexao.execute.return_value.mappings.return_value = [
        {"id": 100, "skin_id": "skin-ak47"},
        {"id": 101, "skin_id": "skin-ak47"},
        {"id": 200, "skin_id": "skin-awp"},
    ]

    resultado = bloquear_itens_catalogo_por_skin_ids(
        conexao,
        {"skin-ak47", "skin-awp"},
    )

    assert resultado == [100, 101, 200]

    conexao.execute.assert_called_once()

def test_bloquear_itens_remove_duplicacoes():
    """Retorna IDs comerciais únicos e ordenados."""

    conexao = Mock()
    conexao.execute.return_value.mappings.return_value = [
        {"id": 200, "skin_id": "skin-awp"},
        {"id": 100, "skin_id": "skin-ak47"},
        {"id": 200, "skin_id": "skin-ak47"},
        {"id": 101, "skin_id": "skin-ak47"},
    ]

    resultado = bloquear_itens_catalogo_por_skin_ids(
        conexao,
        {"skin-awp", "skin-ak47"},
    )

    assert resultado == [100, 101, 200]

def test_bloquear_itens_conjunto_vazio():
    """Não executa SQL quando o conjunto está vazio."""

    conexao = Mock()

    resultado = bloquear_itens_catalogo_por_skin_ids(
        conexao,
        set(),
    )

    assert resultado == []

    conexao.execute.assert_not_called()

def test_bloquear_itens_normaliza_skin_ids():
    """Remove espaços e duplicações dos identificadores."""

    conexao = Mock()
    conexao.execute.return_value.mappings.return_value = []

    bloquear_itens_catalogo_por_skin_ids(
        conexao,
        {
            " skin-ak47 ",
            "skin-ak47",
            " skin-awp ",
        },
    )

    parametros = conexao.execute.call_args.args[1]

    assert parametros["skin_ids"] == (
        "skin-ak47",
        "skin-awp",
    )

def test_bloquear_itens_utiliza_app_id_personalizado():
    """Encaminha o app_id informado pelo chamador."""

    conexao = Mock()
    conexao.execute.return_value.mappings.return_value = []

    bloquear_itens_catalogo_por_skin_ids(
        conexao,
        {"skin-ak47"},
        app_id=999,
    )

    parametros = conexao.execute.call_args.args[1]

    assert parametros["app_id"] == 999
    assert parametros["fonte"] == "csgo_api"

def test_resolver_itens_com_bloqueio_utiliza_colunas_geradas_e_for_update():
    """Confere a seleção de ID e skin_id e os filtros por colunas geradas no SQL com FOR UPDATE."""

    conexao = Mock()
    conexao.execute.return_value.mappings.return_value = []

    resultado = resolver_itens_catalogo_por_skin_ids_com_bloqueio(
        conexao,
        {"skin-ak47"},
    )

    assert resultado == {}
    conexao.execute.assert_called_once()

    consulta = conexao.execute.call_args.args[0]
    parametros = conexao.execute.call_args.args[1]

    sql = str(consulta)

    assert "SELECT i.id, i.skin_id_origem AS skin_id" in " ".join(sql.split())
    assert "FROM itens_catalogo AS i" in sql

    assert "i.app_id = :app_id" in sql
    assert "i.fonte_origem = :fonte" in sql
    assert "i.skin_id_origem IN" in sql

    assert "ORDER BY" in sql
    assert "i.id ASC" in sql
    assert "FOR UPDATE" in sql

    assert "JSON_VALID" not in sql
    assert "JSON_EXTRACT" not in sql
    assert "JSON_UNQUOTE" not in sql

    assert "IN (__[POSTCOMPILE_skin_ids])" in sql

    assert "skin_ids" in consulta._bindparams

    assert (
        consulta._bindparams["skin_ids"].expanding
        is True
    )

    assert parametros == {
        "app_id": 730,
        "fonte": "csgo_api",
        "skin_ids": ("skin-ak47",),
    }

@pytest.mark.parametrize(
    "app_id",
    [
        0,
        -1,
        None,
        True,
        "730",
    ],
)

def test_bloquear_itens_rejeita_app_id_invalido(
    app_id,
):
    """Rejeita identificadores de aplicação inválidos."""

    conexao = Mock()

    with pytest.raises(
        ValueError,
        match="app_id deve ser um inteiro positivo",
    ):
        bloquear_itens_catalogo_por_skin_ids(
            conexao,
            {"skin-ak47"},
            app_id=app_id,
        )

    conexao.execute.assert_not_called()

@pytest.mark.parametrize(
    "skin_ids",
    [
        None,
        [],
        ("skin-ak47",),
        "skin-ak47",
    ],
)

def test_bloquear_itens_rejeita_conjunto_invalido(
    skin_ids,
):
    """Exige que skin_ids seja um set."""

    conexao = Mock()

    with pytest.raises(
        ValueError,
        match="skin_ids devem ser fornecidos como um conjunto",
    ):
        bloquear_itens_catalogo_por_skin_ids(
            conexao,
            skin_ids,
        )

    conexao.execute.assert_not_called()

@pytest.mark.parametrize(
    "skin_id",
    [
        None,
        123,
        True,
        (),
        "",
        "   ",
    ],
)

def test_bloquear_itens_rejeita_skin_id_invalido(
    skin_id,
):
    """Rejeita identificadores inválidos ou vazios."""

    conexao = Mock()

    with pytest.raises(ValueError):
        bloquear_itens_catalogo_por_skin_ids(
            conexao,
            {skin_id},
        )

    conexao.execute.assert_not_called()

def test_bloquear_itens_rejeita_skin_id_muito_longo():
    """Rejeita identificadores acima de 150 caracteres."""

    conexao = Mock()

    with pytest.raises(
        ValueError,
        match="skin_id não pode exceder 150 caracteres",
    ):
        bloquear_itens_catalogo_por_skin_ids(
            conexao,
            {"x" * 151},
        )

    conexao.execute.assert_not_called()

@pytest.mark.parametrize(
    "item_id",
    [
        0,
        -1,
        None,
        True,
        "100",
    ],
)

def test_bloquear_itens_rejeita_id_comercial_invalido(
    item_id,
):
    """Rejeita IDs internos inválidos retornados pelo banco."""

    conexao = Mock()
    conexao.execute.return_value.mappings.return_value = [
        {"id": item_id, "skin_id": "skin-ak47"},
    ]

    with pytest.raises(
        RuntimeError,
        match="ID comercial inválido",
    ):
        bloquear_itens_catalogo_por_skin_ids(
            conexao,
            {"skin-ak47"},
        )

def test_bloquear_itens_propaga_erro_banco():
    """Propaga falhas durante a execução da consulta."""

    conexao = Mock()
    conexao.execute.side_effect = RuntimeError(
        "Falha ao executar bloqueio."
    )

    with pytest.raises(
        RuntimeError,
        match="Falha ao executar bloqueio",
    ):
        bloquear_itens_catalogo_por_skin_ids(
            conexao,
            {"skin-ak47"},
        )

def test_bloquear_itens_nao_gerencia_transacao():
    """Mantém o controle transacional no chamador."""

    conexao = Mock()
    conexao.execute.return_value.mappings.return_value = [
        {"id": 100, "skin_id": "skin-ak47"},
    ]

    bloquear_itens_catalogo_por_skin_ids(
        conexao,
        {"skin-ak47"},
    )

    conexao.begin.assert_not_called()
    conexao.commit.assert_not_called()
    conexao.rollback.assert_not_called()
    
def test_resolver_itens_com_bloqueio_agrupa_variantes_por_skin():
    """Agrupa IDs comerciais por skin em ordem determinística, sem duplicatas."""
    
    conexao = Mock()
    conexao.execute.return_value.mappings.return_value = [
        {"id": 200, "skin_id": "skin-awp"},
        {"id": 101, "skin_id": "skin-ak47"},
        {"id": 100, "skin_id": "skin-ak47"},
        {"id": 101, "skin_id": "skin-ak47"},
    ]

    resultado = resolver_itens_catalogo_por_skin_ids_com_bloqueio(
        conexao,
        {"skin-awp", "skin-ak47", "skin-ausente"},
    )

    assert list(resultado.items()) == [
        ("skin-ak47", [100, 101]),
        ("skin-awp", [200]),
    ]
    conexao.execute.assert_called_once()

@pytest.mark.parametrize(
    ("registro", "mensagem"),
    [
        ({"id": 100, "skin_id": "skin-outra"}, "skin_id não solicitado"),
        ({"id": 100, "skin_id": None}, "skin_id não solicitado"),
        ({"id": 100}, "registro inválido"),
        ({"skin_id": "skin-ak47"}, "registro inválido"),
    ],
)

def test_resolver_itens_com_bloqueio_rejeita_registro_invalido(
    registro,
    mensagem,
):
    """Rejeita registros com campos ausentes ou skin_id inválido ou não solicitado."""
    
    conexao = Mock()
    conexao.execute.return_value.mappings.return_value = [registro]

    with pytest.raises(RuntimeError, match=mensagem):
        resolver_itens_catalogo_por_skin_ids_com_bloqueio(
            conexao,
            {"skin-ak47"},
        )

def test_obter_itens_por_skin_ids_envia_identificadores_ordenados():
    """Envia os skin_ids normalizados em ordem determinística."""

    conexao = Mock()

    conexao.execute.return_value.mappings.return_value = []

    obter_itens_catalogo_ids_por_skin_ids(
        conexao,
        {
            "skin-z",
            "skin-a",
            "skin-m",
        },
    )

    parametros = conexao.execute.call_args.args[1]

    assert parametros["skin_ids"] == (
        "skin-a",
        "skin-m",
        "skin-z",
    )

    conexao.execute.assert_called_once()