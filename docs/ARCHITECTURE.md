# Skinexa — Arquitetura

## Visão geral

O Skinexa utiliza uma arquitetura modular em camadas,
com separação entre HTTP, regras de negócio, persistência
e integrações externas. A Application Factory `create_app()`, em
[`src/skinexa/__init__.py`](../src/skinexa/__init__.py), registra os
Blueprints de início, autenticação, dashboard e mercado.

## Tecnologias

- Python 3.12 e Flask
- Application Factory e Blueprints
- SQLAlchemy Core e MySQL
- Poetry
- Jinja2, HTML, CSS, JavaScript e Bootstrap
- Pytest

As versões das dependências Python estão no [pyproject.toml](../pyproject.toml).

## Fluxo principal

```text
Frontend
   |
   v
Flask / Blueprints
   |
   v
Services
   |
   +----> Database / Queries ----> MySQL
   |
   +----> Integrations ----> APIs externas
   |
   +----> DTOs / Domain / Utils
```

## Responsabilidades

### Routes

Módulos em `src/skinexa/blueprints/<área>/routes.py`.

- Receber requisições HTTP.
- Validar dados de entrada pertinentes à interface.
- Verificar autenticação e autorização.
- Chamar services.
- Retornar HTML ou JSON.
- Evitar SQL e regras de persistência complexas.

### Services

Módulos em [`src/skinexa/services/`](../src/skinexa/services/).

- Implementar regras de negócio.
- Coordenar normalização e persistência.
- Validar relacionamentos.
- Integrar componentes existentes.
- Não assumir responsabilidades específicas do HTTP.

### Database / Queries

Consultas em [`src/skinexa/database/queries/`](../src/skinexa/database/queries/).

- Centralizar SQL parametrizado.
- Implementar consultas e operações de persistência.
- Preservar constraints e contratos.
- Não abrir ou confirmar transações quando o contrato
  definir controle transacional pelo chamador.

### Integrations

Clients e normalizadores em [`src/skinexa/integrations/`](../src/skinexa/integrations/).

- Comunicar-se com CSGO-API, marketplaces e outros serviços.
- Implementar clients externos.
- Tratar respostas e erros das APIs.
- Normalizar formatos externos.

### DTOs e Domain

[`dto/`](../src/skinexa/dto/) define contratos para transportar dados.
[`domain/`](../src/skinexa/domain/) reúne conceitos do produto, como
preços de mercado e comparação de preços.

- Representar contratos e conceitos internos.
- Evitar acoplamento direto com formatos HTTP externos.
- Manter conceitos de preços agregados e listings separados.

### Utils

[`utils/`](../src/skinexa/utils/) reúne funções reutilizáveis de conversão,
serialização, raridade e arredondamento monetário.

### Scripts

Os comandos operacionais ficam em [`scripts/`](../scripts/).

- Expor comandos operacionais.
- Controlar parâmetros de execução.
- Exibir prévias e relatórios.
- Coordenar lotes e tentativas.
- Exigir confirmação explícita para gravações reais.

## Identidade dos itens

O catálogo comercial utiliza como identidade:

(app_id, nome_mercado)

A CSGO-API fornece identificadores externos que ajudam
a relacionar variantes comerciais à mesma skin-base.

Um skin_id pode corresponder a vários registros comerciais.

Um skin_id não deve pertencer simultaneamente a coleções
diferentes dentro da regra de exclusividade estabelecida.

## Comparação de preços

Os providers externos podem ter contratos distintos.

A normalização deve produzir representações internas
compatíveis, preservando origem, moeda, disponibilidade
e momento da coleta.

Listings individuais não devem ser confundidos com
preços agregados de mercado.

## Autenticação

O Steam OpenID autentica o usuário e fornece o SteamID. A obtenção do perfil básico é feita pela integração de perfil Steam.

## Transações

Services de importação podem receber uma Connection
pertencente a uma transação externa.

O wrapper de importação de coleções mantém uma única `Connection`
durante o processamento de cada lote. Os testes com SQLite verificam
essa fronteira com persistência simulada. O alcance dos locks e os
efeitos da concorrência no InnoDB estão tratados em [DATABASE.md](DATABASE.md).

As queries desse fluxo deixam o `commit` e o `rollback` a cargo do chamador.

## Evolução

A arquitetura pode ser refinada durante o desenvolvimento,
mas alterações estruturais relevantes devem:

1. Ser justificadas.
2. Ser implementadas incrementalmente.
3. Ter testes adequados.
4. Ser registradas em [DECISIONS.md](DECISIONS.md).
5. Respeitar o [ROADMAP.md](ROADMAP.md).