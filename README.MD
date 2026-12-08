<div align="center">

<img src="src/skinexa/static/images/logo_readme.png" alt="Skinexa" width="200">

---

<p>
    Plataforma web para centralização, acompanhamento e análise do mercado de itens de Counter-Strike 2.
</p>

</div>

<br>

> 🚧 **Projeto em desenvolvimento**
>
> Funcionalidades, arquitetura e documentação podem sofrer alterações até a consolidação da versão 1.0.

## 📖 Sobre o projeto

O **Skinexa** é um projeto pessoal de engenharia de software voltado ao acompanhamento do mercado de itens do Counter-Strike 2. Seu desenvolvimento reúne práticas de arquitetura, segurança, persistência de dados, testes automatizados e integração com APIs externas.

## 🎯 Problema

Atualmente, jogadores, colecionadores e interessados no mercado de itens do Counter-Strike 2 precisam acessar diferentes plataformas para:

- pesquisar itens;
- acompanhar preços;
- comparar marketplaces;
- analisar históricos de preços;
- acompanhar variações de valor;
- configurar alertas.

Essa fragmentação dificulta o acompanhamento do mercado e torna o processo pouco prático.

## 💡 Solução

O Skinexa reúne dados de diferentes marketplaces em uma única interface. A centralização reduz a necessidade de alternar entre plataformas para acompanhar o mercado.

## 🚀 Funcionalidades planejadas para a versão 1.0

A base atual inclui autenticação Steam, pesquisa e listagem no Mercado,
consulta de preços persistidos e integrações iniciais com Skinport e
CSFloat. O checklist do [roadmap técnico](docs/ROADMAP.md) indica o que
já foi concluído e o que continua planejado.

### Autenticação

- Login com Steam (OpenID)
- Logout
- Identificação do usuário por meio da conta Steam

### Dashboard

- Visão geral do mercado
- Itens favoritos
- Alertas ativos
- Indicadores de preços
- Variações de mercado
- Gráficos e informações relevantes

### Pesquisa de itens

- Buscar itens do Counter-Strike 2
- Visualizar informações detalhadas
- Filtrar e ordenar resultados

### Comparação de preços

- Comparar preços da Skinport e do CSFloat, com integrações iniciais implementadas
- Incluir o Steam Community Market como fonte de preços
- Arquitetura preparada para integração com novos marketplaces

### Histórico de preços

- Registro das coletas de preço
- Consulta da evolução e das variações de preços ao longo do tempo
- Visualização por meio de gráficos e indicadores

### Favoritos

- Adicionar itens aos favoritos
- Remover itens dos favoritos
- Listar itens acompanhados

### Alertas

- Alerta de preço acima de determinado valor
- Alerta de preço abaixo de determinado valor
- Monitoramento dos itens selecionados
- Notificações internas

### Perfil

- Avatar Steam
- Nome de exibição
- SteamID
- Informações públicas da conta utilizadas pela aplicação

### Configurações

- Tema
- Idioma
- Moeda
- Preferências de notificações

## 🧱 Tecnologias utilizadas

### Backend

- Python
- Flask
- SQLAlchemy Core
- Flask-Login
- Flask-WTF

### Frontend

- HTML5
- CSS3
- Bootstrap 5.3
- JavaScript

### Banco de dados

- MySQL

### Integrações

- Steam OpenID e perfil básico Steam
- CSGO-API
- Skinport
- CSFloat
- Banco Central do Brasil (BCB)

### Ferramentas

- Poetry
- Pytest
- Git
- GitHub

## 🏗️ Arquitetura

O projeto utiliza uma organização modular, separando responsabilidades entre rotas, serviços, integrações externas, acesso a dados, DTOs, domínio e utilitários.

```text
Cliente (Browser)
        │
        ▼
Frontend
HTML / CSS / Bootstrap / JavaScript
        │
        ▼
Flask
Blueprints / Routes
        │
        ▼
Services
Regras e orquestração da aplicação
        │
   ┌────┴─────────────┐
   ▼                  ▼
Database          Integrations
SQLAlchemy Core       │
   │            ┌─────┴─────────────┐
   ▼            ▼         ▼         ▼
 MySQL        Steam    Skinport   CSFloat
```

Essa separação reduz o acoplamento entre as regras da aplicação, persistência e serviços externos, facilitando testes, manutenção e inclusão de novas integrações.

A aplicação também utiliza objetos de domínio e DTOs para separar os formatos recebidos de serviços externos das representações utilizadas internamente pelo Skinexa.

## 📂 Estrutura do projeto

```text
A estrutura completa do projeto será documentada após a consolidação da arquitetura da versão 1.0.
```

## 🧪 Testes

O projeto utiliza **Pytest** para testes automatizados das principais camadas da aplicação.

Atualmente, a suíte possui testes envolvendo:

- autenticação;
- tratamento de erros;
- persistência e histórico de preços;
- integrações externas;
- normalização de dados;
- comparação e consulta de preços;
- acesso a dados;
- rotas;
- services;
- funções utilitárias.

Para executar a suíte:

```bash
poetry run pytest
```

## 💻 Como rodar a aplicação localmente

> ⚠️ As instruções de execução ainda podem sofrer alterações enquanto a versão 1.0 está em desenvolvimento.

Após clonar o repositório, use [`.env.example`](.env.example) como
referência para configurar o arquivo `.env` local. A aplicação precisa
de acesso a um esquema MySQL preparado manualmente. A reprodução integral
do esquema em um ambiente novo ainda precisa ser documentada.

```bash
# Clonar o repositório
git clone https://github.com/ProjetosDevVviniciws/Skinexa.git

# Entrar na pasta
cd Skinexa

# Instalar as dependências
poetry install

# Executar a aplicação
poetry run python run.py
```

## 🗄️ Banco de dados

O modelo de dados está sendo desenvolvido para abranger usuários e configurações, plataformas de mercado, catálogo de itens, anúncios e seus acessórios, histórico de preços, favoritos, alertas e notificações.

Consulte a [documentação do banco de dados](docs/DATABASE.md) para detalhes sobre o esquema, os índices e as transações.

## 🗺️ Roadmap

### Versão 1.0

- [x] Autenticação com Steam
- [x] Integração inicial com marketplaces
- [x] Estrutura de comparação de preços
- [x] Infraestrutura base do histórico de preços
- [x] Testes automatizados da base atual
- [ ] Catálogo e pesquisa de itens
- [ ] Comparação completa entre marketplaces
- [ ] Histórico e gráficos de preços
- [ ] Dashboard
- [ ] Favoritos
- [ ] Alertas
- [ ] Notificações
- [ ] Configurações
- [ ] Dockerização
- [ ] Revisão de segurança
- [ ] Testes finais
- [ ] Deploy

### Futuras versões

- [ ] Novos marketplaces
- [ ] Histórico e analytics avançados
- [ ] Dashboard avançado
- [ ] Insights de mercado
- [ ] Aplicativo mobile
- [ ] Push notifications

## 📚 Documentação técnica

- [Roadmap técnico](docs/ROADMAP.md)
- [Estado atual do desenvolvimento](docs/STATUS.md)
- [Arquitetura da aplicação](docs/ARCHITECTURE.md)
- [Banco de dados](docs/DATABASE.md)
- [Importações do catálogo](docs/IMPORTS.md)
- [Estratégia de testes](docs/TESTING.md)
- [Decisões arquiteturais](docs/DECISIONS.md)

## 📄 Licença

Este projeto está licenciado sob a licença MIT.

Consulte o arquivo [LICENSE](LICENSE) para mais informações.