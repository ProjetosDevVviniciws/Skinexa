# SKINEXA 1.0 — ROADMAP TÉCNICO DEFINITIVO

O Skinexa 1.0 é uma plataforma para pesquisa de itens do Counter-Strike 2, acompanhamento de preços, análise histórica e comparação entre marketplaces. O acesso usa Steam OpenID, e o Steam Community Market está previsto como fonte de preços. Inventário pessoal e sincronização do Steam Inventory estão fora do escopo.

---

## 0. Fundação do projeto ✅

### 0.1 Backend e infraestrutura base

- [x] Flask
- [x] Application Factory
- [x] Configuração por ambiente
- [x] python-dotenv
- [x] SQLAlchemy Core
- [x] MySQL
- [x] Poetry
- [x] Estrutura modular da aplicação
- [x] Tratamento centralizado de erros

### 0.2 Arquitetura em camadas

- [x] Blueprints
- [x] Services
- [x] Repositories / Queries
- [x] Integrations
- [x] DTOs
- [x] Domain
- [x] Utils

## 1. Autenticação com Steam ✅

Corresponde a **[x] Autenticação com Steam** no README.

### 1.1 Integração

- [x] Steam OpenID
- [x] Login
- [x] Callback/retorno OpenID
- [x] Validação da resposta Steam

### 1.2 Usuário

- [x] Criação do usuário
- [x] Atualização do usuário existente
- [x] Perfil básico Steam
- [x] SteamID
- [x] Nome de exibição
- [x] Avatar quando disponível
- [x] URL do perfil quando disponível

### 1.3 Sessão

- [x] Flask-Login
- [x] Sessão autenticada
- [x] Proteção de rotas
- [x] Logout

### 1.4 Qualidade

- [x] Tratamento de falhas
- [x] Testes automatizados
- [x] Fluxo real de login/logout validado

## 2. Integração inicial com marketplaces ✅

Corresponde a **[x] Integração inicial com marketplaces** no README.

### 2.1 Skinport ✅

- [x] Client
- [x] DTO externo
- [x] Normalizador
- [x] Service
- [x] Tratamento de falhas
- [x] Testes

**Pendente de validação futura:**

- [ ] Reavaliar acesso/funcionamento real da API quando necessário

### 2.2 CSFloat ✅

- [x] Client
- [x] DTO
- [x] Listings
- [x] Agregação
- [x] Conversão USD → BRL
- [x] Integração BCB/PTAX
- [x] Service
- [x] Tratamento de falhas
- [x] Testes

**Pendente de validação futura:**

- [ ] Reavaliar autenticação/acesso real quando necessário

## 3. Estrutura de comparação de preços ✅

Corresponde a **[x] Estrutura de comparação de preços** no README.

### 3.1 Domínio

- [x] PrecoMercado
- [x] UltimoPrecoMercado
- [x] Representação normalizada de preços
- [x] Padronização entre providers

### 3.2 Infraestrutura

- [x] plataformas_mercado
- [x] DTOs externos
- [x] Normalização
- [x] Service genérico de preços
- [x] Service de comparação

### 3.3 Mercado

- [x] `/mercado/`
- [x] `/mercado/item/<int:item_catalogo_id>`
- [x] API de preços em `/mercado/item/<int:item_catalogo_id>/precos`
- [x] Serializers

### 3.4 Qualidade

- [x] Testes de comparação
- [x] Testes dos services relacionados

## 4. Histórico de preços — infraestrutura base ✅

Corresponde a **[x] Infraestrutura base do histórico de preços** no README.

### 4.1 Banco

- [x] historico_precos
- [x] Relacionamento com item
- [x] Relacionamento com marketplace
- [x] Data/hora da coleta
- [x] Valores monetários
- [x] Índices necessários da estrutura atual

### 4.2 Persistência

- [x] Repository/queries
- [x] Inserção de registros históricos
- [x] Consulta dos preços persistidos
- [x] Estrutura que não sobrescreve coletas anteriores

### 4.3 Services

- [x] Integração com infraestrutura de preços
- [x] Persistência dos resultados normalizados

### 4.4 Qualidade

- [x] Testes automatizados

A infraestrutura existe. A experiência completa de séries temporais e gráficos será implementada na etapa 8.

## 5. Testes automatizados da base atual ✅

Corresponde a **[x] Testes automatizados da base atual** no README.

### 5.1 Áreas com testes automatizados

- [x] Auth
- [x] Core/errors
- [x] Dashboard base
- [x] Database
- [x] BCB
- [x] CSFloat
- [x] Skinport
- [x] Steam OpenID
- [x] Mercado
- [x] Services
- [x] Utils

### 5.2 Validação da base do projeto

- [x] Testes automatizados da base
- [x] Smoke tests da aplicação
- [x] Validação do login com Steam
- [x] Validação da navegação
- [x] Validação do logout

## 6. Catálogo e pesquisa de itens — em andamento

Corresponde a **[ ] Catálogo e pesquisa de itens** no README.

### 6.1 Revisão do domínio

- [x] Revisar itens_catalogo
- [x] Alinhar o modelo do catálogo ao escopo comercial do Skinexa 1.0
- [x] Revisar constraints
- [x] Revisar índices
- [x] Revisar campos necessários para identificação entre marketplaces

### 6.2 Categorias suportadas

Manter suporte para:

- [x] Skins
- [x] Facas
- [x] Luvas
- [x] Adesivos
- [x] Caixas
- [x] Agentes
- [x] Patches
- [x] Chaveiros
- [x] Graffiti
- [x] Music kits
- [x] Outros itens comercializáveis

### 6.3 Origem dos dados

- [x] Definir estratégia de alimentação do catálogo
- [x] Definir identificação canônica do item
- [x] Definir relacionamento entre catálogo e providers
- [x] Evitar duplicação do mesmo item entre marketplaces

#### 6.3.1 Alimentação inicial do catálogo ✅

- [x] Selecionar fonte de dados de itens CS2
- [x] Implementar importador/serviço de alimentação
- [x] Normalizar itens para o domínio interno
- [x] Inserir ou atualizar sem duplicações
- [x] Validar categorias, imagens e atributos
- [x] Popular o catálogo com itens comerciais do Counter-Strike 2
- [x] Testes automatizados

#### 6.3.2 Expansão e diversificação do catálogo ✅

Nova etapa — após 6.3.1 e antes de 6.8.

- [x] Ampliar as categorias suportadas pelo cliente CSGO-API
- [x] Analisar os atributos e a estrutura dos registros de cada categoria
- [x] Implementar normalizadores para as categorias adicionais
- [x] Adaptar a normalização em lote para múltiplas categorias
- [x] Tratar itens sem identificador comercial e identificar registros não comercializáveis
- [x] Reutilizar os upserts e o serviço de importação existentes
- [x] Validar imagens, raridades, categorias e atributos específicos
- [x] Importar todas as categorias elegíveis para itens_catalogo
- [x] Validar ausência de duplicações e integridade dos relacionamentos
- [x] Implementar e executar testes automatizados

#### 6.3.3 Enriquecimento e relacionamentos — em andamento

**Objetivo:** relacionar itens comerciais a coleções e outros agrupamentos da CSGO-API, aplicando as regras de associação e os limites transacionais definidos para a importação.

**Resumo do roadmap original:**

- [x] Enriquecimento inicial das coleções
- [x] Diagnóstico das fontes e categorias
- [x] Modelagem relacional
- [ ] Integração e normalização — **parcialmente implementadas**. O fluxo operacional de coleções e a orquestração integrada de contêineres e conteúdos foram implementados e testados. Restam os scripts operacionais dos demais agrupamentos e as verificações de encerramento da etapa
- [ ] Enriquecimento de outros agrupamentos — serviços de contêineres e conteúdos concluídos. A execução operacional permanece pendente
- [ ] Testes e validação — **testes unitários, transacionais e do fluxo operacional de coleções disponíveis**, incluindo os serviços de contêineres e conteúdos. Restam verificações operacionais complementares e a validação empírica no InnoDB, adiada para reavaliação na estabilização

##### 6.3.3.1 Diagnóstico e modelagem relacional

- [x] Analisar a estrutura das coleções e os identificadores externos da CSGO-API
- [x] Definir que uma skin-base (`skin_id`) pode representar múltiplas variantes comerciais
- [x] Estabelecer a regra de exclusividade: cada `skin_id` deve estar vinculado a uma única coleção
- [x] Modelar `colecoes_catalogo`
- [x] Modelar `itens_colecoes_catalogo`
- [x] Modelar `conteineres_catalogo`
- [x] Modelar `conteudos_conteineres_catalogo`
- [x] Criar queries de persistência das entidades e dos relacionamentos previstos
- [x] Criar DTOs relacionados às coleções e aos agrupamentos

##### 6.3.3.2 Normalização e validação das coleções

- [x] Implementar `normalizar_colecao_csgo_api()`
- [x] Implementar `extrair_skin_ids_colecao_csgo_api()`
- [x] Implementar `validar_colecoes_csgo_api()` em [`validacao_colecoes.py`](../src/skinexa/services/catalogo/validacao_colecoes.py)
- [x] Identificar coleções duplicadas por `(fonte, id_externo)` no conjunto recebido
- [x] Identificar `skin_id` associado a coleções diferentes no conjunto recebido
- [x] Validar o conjunto completo no script operacional antes da divisão em lotes (Tarefa 009)
- [x] Criar testes unitários para normalização e validação global

##### 6.3.3.3 Resolução e associação de itens comerciais

- [x] Implementar `obter_itens_catalogo_ids_por_skin_ids()`
- [x] Resolver as variantes comerciais cadastradas para um `skin_id`
- [x] Implementar persistência dos relacionamentos item ↔ coleção
- [x] Implementar `obter_colecoes_catalogo_por_skin_ids()` para consultar vínculos existentes
- [x] Identificar conflitos entre coleção pretendida e associações existentes
- [x] Implementar `associar_itens_colecao_catalogo()`
- [x] Implementar `bloquear_itens_catalogo_por_skin_ids()` com `SELECT ... FOR UPDATE`
- [x] Integrar a sequência resolução com bloqueio → leitura dos vínculos → validação → persistência, reutilizando o mapa bloqueado da Tarefa 003
- [x] Testar o comportamento e a ordem das chamadas com mocks
- [ ] Reavaliar a exclusividade sob concorrência real na estabilização, conforme a etapa 6.3.3.6

##### 6.3.3.4 Importação e fronteiras transacionais

- [x] Consolidar a persistência de coleções em `_persistir_lote_colecoes_preparadas()`, reutilizando os DTOs e `skin_ids` preparados pelo script
- [x] Validar todo o conjunto antes de gravar e processar os DTOs em ordem canônica por `(fonte, id_externo)`
- [x] Usar `importar_lote_colecoes_preparadas_csgo_api_transacional()` como entrada pública da persistência, com `engine.begin()` por lote
- [x] Manter o controle de transações fora das queries
- [x] Criar testes do wrapper transacional com SQLite temporário: commit, rollback e independência entre lotes
- [ ] Reavaliar commit, rollback e reexecução após falhas no MySQL durante a estabilização

##### 6.3.3.5 Indexação e otimização das consultas por `skin_id`

- [x] Inspecionar índices existentes em `itens_catalogo`
- [x] Identificar o custo da consulta baseada em extração direta de JSON
- [x] Validar os tipos e comprimentos dos dados JSON existentes
- [x] Criar no MySQL de desenvolvimento a coluna gerada virtual `fonte_origem`
- [x] Criar no MySQL de desenvolvimento a coluna gerada virtual `skin_id_origem`
- [x] Criar `idx_itens_catalogo_origem_skin (app_id, fonte_origem, skin_id_origem)`
- [x] Confirmar por `EXPLAIN` o uso do novo índice na busca por uma skin real
- [x] Reduzir a estimativa `rows` da consulta de referência de 20.111 para 10 — **não representa medição de tempo ou de linhas bloqueadas**
- [x] Atualizar `obter_itens_catalogo_ids_por_skin_ids()` para utilizar as colunas geradas
- [x] Atualizar `bloquear_itens_catalogo_por_skin_ids()` para utilizar as colunas geradas
- [x] Atualizar `obter_colecoes_catalogo_por_skin_ids()` para utilizar as colunas geradas
- [x] Ajustar testes unitários das queries atualizadas
- [x] Documentar as colunas geradas e o índice criados manualmente no MySQL Workbench, conforme [DATABASE.md](DATABASE.md)
- [ ] Reavaliar na estabilização o plano dos `JOINs` com dados representativos

**Evidências registradas:** no diagnóstico mais recente, `itens_catalogo` continha **45.388** registros, dos quais **20.775** tinham `skin_id`; `colecoes_catalogo` e `itens_colecoes_catalogo` continham **0** registros. O `EXPLAIN` do `JOIN` iniciou pela tabela de relacionamentos vazia; não é evidência suficiente do desempenho futuro com dados populados.

##### 6.3.3.6 Concorrência e integridade real no MySQL

A revisão estática foi concluída na Tarefa 005. A infraestrutura
dedicada e a validação empírica foram adiadas. Os itens abaixo ficam
para reavaliação na estabilização, especialmente antes de habilitar
múltiplos escritores. A etapa atual segue a [estratégia de testes](TESTING.md).

- [ ] Validar planos de execução e alcance efetivo dos bloqueios no InnoDB. A revisão estática da Tarefa 005 manteve o `JOIN ... FOR UPDATE`.
- [ ] Avaliar índices e ordem efetiva de aquisição dos bloqueios
- [ ] Investigar deadlocks e níveis de isolamento relevantes
- [ ] Testar associações concorrentes à mesma skin-base
- [ ] Testar conflitos quando ainda não existe associação
- [ ] Verificar que uma skin-base não termina associada a coleções distintas
- [ ] Testar rollback integral de um lote com falha intermediária
- [ ] Testar reexecução idempotente de lotes confirmados
- [ ] Validar recuperação de conexão sem duplicações nem conflitos
- [ ] Reavaliar a necessidade de infraestrutura dedicada para a validação futura em ambiente isolado

##### 6.3.3.7 Agrupamentos adicionais e contêineres

- [x] Implementar associações necessárias às demais categorias de itens, vinculando o próprio contêiner da CSGO-API ao seu item comercial. [Contrato da associação](IMPORTS.md#associação-do-contêiner-ao-seu-item-comercial)
- [x] Concluir a orquestração dos contêineres da CSGO-API. [Contrato da importação por lote](IMPORTS.md#orquestração-dos-contêineres-da-csgo-api)
- [x] Concluir a orquestração dos conteúdos dos contêineres. [Contrato integrado](IMPORTS.md#orquestração-integrada-dos-conteúdos-dos-contêineres)
- [x] Validar resolução dos itens comerciais associados aos contêineres. Cobertura da associação e da orquestração integrada com mocks e SQLite
- [x] Proteger integridade e idempotência dos vínculos no contrato lógico, sob a premissa de escritor único, com evidências em mocks e SQLite
- [x] Adicionar testes dos novos fluxos. Regressão completa com **984 testes aprovados** na revisão independente final. [Cobertura](TESTING.md#orquestração-integrada-dos-conteúdos-dos-contêineres)

**Situação: concluída no escopo funcional**, com aprovação definitiva do
desenvolvedor e atendimento aos seis itens acima. O histórico de validação
consta em [STATUS.md](STATUS.md#baseline-de-testes). A confirmação das
[propriedades físicas do esquema](DATABASE.md#requisitos-para-a-importação-integrada)
é requisito para a futura execução operacional. As validações empíricas
permanecem pendentes em 6.3.3.6 e a integração remota segue o fluxo de CI
documentado em [TESTING.md](TESTING.md#integração-contínua).

##### 6.3.3.8 Scripts operacionais de importação

- [x] Criar o script operacional de importação das coleções (Tarefa 009)
- [x] Consultar a CSGO-API e validar todos os registros antes da divisão em lotes
- [x] Exibir prévia e relatório de validação sem persistência por padrão
- [x] Exigir `--aplicar` e confirmação interativa antes de iniciar a gravação
- [x] Dividir o conjunto ordenado em lotes de até 100 coleções
- [x] Executar os lotes em sequência, com uma transação por lote, e documentar o uso de um único escritor na primeira aplicação
- [x] Implementar até **3 tentativas totais por lote** para desconexões MySQL 2006 e 2013 do PyMySQL na abertura da transação (Tarefa 008B).
- [x] Usar `engine.dispose()` antes de repetir a abertura quando o SQLAlchemy não sinalizar a invalidação da conexão (Tarefa 008B).
- [x] Renovar opcionalmente o pool com `engine.dispose()` entre lotes confirmados, após o commit e somente se houver outro lote. O intervalo é configurável e o padrão ao habilitar é de 10 lotes (Tarefa 008A).
- [x] Implementar a reconciliação de `COMMIT` incerto (Tarefa 008C). Regressão final com 844 testes aprovados. A validação empírica no MySQL/InnoDB segue pendente.
- [x] Consolidar métricas de coleções, relacionamentos e `skin_ids` sem correspondência apenas para lotes confirmados por `COMMIT` ou reconciliados pelo estado persistido
- [x] Testar prévia, confirmação, divisão em lotes e interrupção após falha
- [x] Testar a recuperação na abertura e a interrupção sem nova tentativa quando o `COMMIT` estiver incerto (Tarefa 008B).
- [ ] Planejar scripts operacionais dos demais agrupamentos com os mesmos controles de execução

##### 6.3.3.9 Qualidade e conclusão da etapa

- [x] Criar testes unitários dos serviços e queries de coleções
- [x] Criar testes da validação global das coleções
- [x] Criar testes da entrada transacional com SQLite temporário
- [x] Executar a regressão completa da Tarefa 004: **807 testes aprovados**. Histórico em [STATUS.md](STATUS.md).
- [x] Executar a regressão da Tarefa 009 e da consolidação do serviço: **830** e **800 testes aprovados**, respectivamente.
- [x] Completar testes específicos de contêineres, conteúdos e associações adicionais conforme a nova orquestração. [Evidências](TESTING.md#orquestração-integrada-dos-conteúdos-dos-contêineres)
- [x] Validar prévia, confirmação, lotes, interrupção após falha e consolidação com testes automatizados
- [ ] Verificar idempotência lógica e rollback do fluxo operacional com mocks e SQLite quando aplicável. Os serviços integrados de contêineres e conteúdos já possuem essa cobertura transacional. A verificação operacional dos demais agrupamentos depende de 6.3.3.8
- [ ] Encerrar a etapa 6.3.3 após as verificações da etapa atual. A validação empírica do MySQL permanece registrada na etapa 6.3.3.6

### 6.4 Backend

- [x] DTO de catálogo
- [x] Repository/queries do catálogo
- [x] Funções do serviço de catálogo em [`service.py`](../src/skinexa/services/catalogo/service.py)
- [x] Service de pesquisa

### 6.5 Pesquisa

- [x] Busca por nome
- [x] Busca por identificador
- [x] Busca global
- [x] Autocomplete
- [x] Normalização da busca
- [x] Integração da pesquisa à interface

### 6.6 Filtros

- [x] Tipo
- [x] Arma
- [x] Exterior
- [x] Raridade
- [x] StatTrak
- [x] Souvenir
- [x] Outros filtros relevantes
- [ ] Integração dos filtros à interface

### 6.7 Listagem

- [x] Ordenação
- [x] Paginação
- [x] Limite de resultados

### 6.8 Interface

- [x] Página de resultados
- [x] Cards/listagem
- [x] Integração AJAX + Fetch no Mercado
- [x] Loading state com Fetch
- [x] Empty state
- [x] Error state

### 6.9 Página do item

- [x] Informações gerais
- [x] Imagem
- [x] Nome
- [x] Tipo
- [x] Arma
- [x] Acabamento
- [x] Exterior
- [x] Raridade
- [x] StatTrak
- [x] Souvenir
- [x] Coleção

### 6.10 Integração

- [ ] Catálogo ↔ preços
- [ ] Catálogo ↔ marketplaces

### 6.11 Testes

> Checklist de conclusão da etapa 6 como um todo. Existem testes unitários de queries e services já implementados, mas a validação final integrada permanece pendente.

- [ ] Queries
- [ ] Services
- [ ] Rotas
- [ ] Validações
- [ ] Paginação
- [ ] Filtros
- [ ] Smoke test

## 7. Comparação completa entre marketplaces

Corresponde a **[ ] Comparação completa entre marketplaces** no README.

### 7.1 Base

- [ ] Identificar corretamente o mesmo item entre providers
- [ ] Integrar catálogo ↔ marketplaces
- [ ] Consolidar dados normalizados

### 7.2 Skinport

- [ ] Integrar completamente ao fluxo final
- [ ] Validar comportamento real
- [ ] Tratar indisponibilidade

### 7.3 CSFloat

- [ ] Integrar completamente ao fluxo final
- [ ] Validar comportamento real
- [ ] Tratar indisponibilidade

### 7.4 Steam Community Market

- [ ] Investigar fonte atual de preços
- [ ] Client Steam Market
- [ ] DTO de preço Steam
- [ ] Normalizador
- [ ] Converter para PrecoMercado
- [ ] Integrar ao service genérico
- [ ] Persistir em historico_precos
- [ ] Cache
- [ ] Intervalo mínimo entre consultas
- [ ] Tratamento de 429
- [ ] Retry/backoff
- [ ] Falha independente dos outros providers
- [ ] Testes
- [ ] Validação real
- [ ] Documentar limitações

### 7.5 Comparação

- [ ] Padronização monetária
- [ ] Melhor preço
- [ ] Diferença absoluta
- [ ] Diferença percentual
- [ ] Disponibilidade
- [ ] Última atualização
- [ ] Link para marketplace

### 7.6 Interface

- [ ] Comparação visual
- [ ] Cards dos marketplaces
- [ ] Destaque do melhor preço
- [ ] Provider indisponível sem quebrar a página

### 7.7 Testes

- [ ] Comparação
- [ ] Providers
- [ ] Falhas parciais
- [ ] Conversão monetária
- [ ] Smoke test

## 8. Histórico e gráficos de preços

Corresponde a **[ ] Histórico e gráficos de preços** no README.

- [ ] Coletas históricas
- [ ] Série temporal
- [ ] Período de 7 dias
- [ ] 30 dias
- [ ] 90 dias
- [ ] Períodos maiores
- [ ] Preço mínimo
- [ ] Preço máximo
- [ ] Média
- [ ] Mediana quando disponível
- [ ] Variação absoluta
- [ ] Variação percentual
- [ ] Volume quando disponível
- [ ] Comparação histórica entre marketplaces
- [ ] Preparação dos dados
- [ ] Gráficos
- [ ] Seleção de período
- [ ] Estado sem dados suficientes
- [ ] Testes
- [ ] Smoke test

## 9. Dashboard

Corresponde a **[ ] Dashboard** no README.

### 9.1 Dados

- [ ] Resumo dos favoritos
- [ ] Alertas ativos
- [ ] Notificações recentes
- [ ] Itens acompanhados
- [ ] Maiores altas
- [ ] Maiores quedas
- [ ] Diferenças relevantes entre marketplaces
- [ ] Marketplaces monitorados
- [ ] Últimas atualizações de preços

### 9.2 Interface

- [ ] Cards
- [ ] Indicadores
- [ ] Gráficos
- [ ] Links para detalhes
- [ ] Empty states
- [ ] Loading states
- [ ] Error states
- [ ] Responsividade

### 9.3 Testes

- [ ] Service
- [ ] Queries
- [ ] Rotas
- [ ] Renderização
- [ ] Smoke test

## 10. Favoritos

Corresponde a **[ ] Favoritos** no README.

- [ ] Favoritar item
- [ ] Desfavoritar
- [ ] Impedir duplicidade
- [ ] AJAX quando apropriado
- [ ] Página de favoritos
- [ ] Preço atual
- [ ] Melhor marketplace
- [ ] Variação
- [ ] Empty state
- [ ] Autorização por usuário
- [ ] Testes

## 11. Alertas

Corresponde a **[ ] Alertas** no README.

- [ ] Criar alerta
- [ ] Preço abaixo
- [ ] Preço acima
- [ ] Marketplace específico
- [ ] Qualquer marketplace
- [ ] Ativar/desativar
- [ ] Editar
- [ ] Excluir
- [ ] Avaliar alertas
- [ ] Evitar disparos duplicados
- [ ] Relacionar com usuário
- [ ] Relacionar com item
- [ ] Testes

## 12. Notificações

Corresponde a **[ ] Notificações** no README.

- [ ] Notificação de alerta
- [ ] Central de notificações
- [ ] Contador de não lidas
- [ ] Marcar como lida
- [ ] Marcar todas como lidas
- [ ] Histórico
- [ ] Link para item relacionado
- [ ] Autorização por usuário
- [ ] Testes

## 13. Configurações

Corresponde a **[ ] Configurações** no README.

### 13.1 Perfil

- [ ] SteamID
- [ ] Avatar
- [ ] Nome Steam
- [ ] Link do perfil

### 13.2 Preferências

- [ ] Moeda
- [ ] Idioma
- [ ] Tema
- [ ] Notificações

### 13.3 Conta

- [ ] Dados locais da conta
- [ ] Validações
- [ ] Persistência
- [ ] Autorização
- [ ] Testes

## 14. Listings individuais

Etapa técnica pertencente principalmente à comparação de marketplaces.

### 14.1 Arquitetura

- [ ] Separar conceitualmente preço agregado de listing
- [ ] Avaliar providers que oferecem listings
- [ ] DTO Listing

### 14.2 Dados

Quando disponíveis pelo provider:

- [ ] Marketplace
- [ ] Preço
- [ ] Moeda
- [ ] Float
- [ ] Paint seed
- [ ] Stickers aplicados
- [ ] Sticker wear
- [ ] Outros acessórios
- [ ] Link externo

### 14.3 Aplicação

- [ ] Normalização
- [ ] Cache
- [ ] Service
- [ ] UI
- [ ] Testes

Listings permanecem separados dos preços agregados.

## 15. Estratégia de coleta e atualização de preços

Etapa técnica transversal às integrações e ao histórico.

- [ ] Estratégia de atualização
- [ ] Evitar consultas externas em todo page load
- [ ] Cache
- [ ] TTL
- [ ] Atualização sob demanda quando apropriado
- [ ] Atualização periódica quando apropriado
- [ ] Falha parcial por provider
- [ ] Retry
- [ ] Backoff
- [ ] Rate limits
- [ ] Deduplicação
- [ ] Persistência histórica
- [ ] Registrar última coleta bem-sucedida

**Futuro, somente se necessário:**

- [ ] Scheduler
- [ ] Background worker
- [ ] Fila de jobs

## 16. Design / UX final

Etapa transversal da interface da versão 1.0.

- [ ] Identidade visual Skinexa
- [ ] Navbar/sidebar
- [ ] Cards
- [ ] Market cards
- [ ] Gráficos
- [ ] Tabelas comparativas
- [ ] Skeleton loading
- [ ] Toasts
- [ ] Modais
- [ ] Empty states
- [ ] Error states
- [ ] Responsividade
- [ ] Mobile
- [ ] Acessibilidade
- [ ] Consistência visual entre páginas

## 17. Dockerização

Corresponde a **[ ] Dockerização** no README.

### 17.1 Dockerfile

- [ ] Dockerfile
- [ ] Imagem Python adequada
- [ ] Instalação via Poetry
- [ ] Build reproduzível
- [ ] .dockerignore
- [ ] Usuário não-root
- [ ] Variáveis de ambiente
- [ ] Gunicorn
- [ ] Porta
- [ ] Healthcheck
- [ ] Logs em stdout/stderr
- [ ] Build
- [ ] Execução

### 17.2 Docker Compose

- [ ] Serviço Skinexa
- [ ] Serviço MySQL
- [ ] Volumes
- [ ] Network
- [ ] Environment
- [ ] Healthchecks
- [ ] Persistência do banco

### 17.3 Validação

- [ ] Subir stack completa
- [ ] Validar comunicação Flask ↔ MySQL
- [ ] Smoke test
- [ ] Documentação Docker

## 18. Revisão de segurança

Corresponde a **[ ] Revisão de segurança** no README.

- [ ] Steam OpenID
- [ ] Flask-Login
- [ ] CSRF
- [ ] Autorização
- [ ] Isolamento por usuario_id
- [ ] Validação de parâmetros
- [ ] SQL parametrizado
- [ ] Sessão
- [ ] Cookies
- [ ] Secrets
- [ ] Variáveis de ambiente
- [ ] Rate limiting do Skinexa quando necessário
- [ ] Security headers
- [ ] Tratamento seguro de erros
- [ ] Dependências
- [ ] Verificar ausência de credenciais no Git
- [ ] Revisão das configurações de produção

## 19. Qualidade de código

Etapa técnica incorporada principalmente aos testes finais.

- [ ] Unit tests
- [ ] Services
- [ ] Repositories/queries
- [ ] Integrations
- [ ] Blueprints
- [ ] Domain
- [ ] Utils
- [ ] Fluxos críticos
- [ ] Falhas externas
- [ ] Cobertura
- [ ] Lint
- [ ] Formatter
- [ ] Typing
- [ ] Código morto
- [ ] Imports órfãos

## 20. Performance

Etapa técnica da estabilização da versão 1.0.

- [ ] Revisar queries
- [ ] Revisar índices
- [ ] Detectar N+1
- [ ] Paginação
- [ ] Cache
- [ ] Pool SQLAlchemy
- [ ] Requests externos
- [ ] Timeouts
- [ ] Payloads JSON
- [ ] Medir antes de otimizar

## 21. Observabilidade

Etapa técnica necessária para operação e deploy.

- [ ] Logging estruturado
- [ ] Identificar falhas por provider
- [ ] Tempo das consultas externas
- [ ] Última coleta bem-sucedida
- [ ] Registrar/tratar 429
- [ ] Timeouts
- [ ] Erros inesperados
- [ ] Healthcheck
- [ ] Logs adequados para produção

## 22. Testes finais

Corresponde a **[ ] Testes finais** no README.

- [ ] Autenticação
- [ ] Catálogo
- [ ] Pesquisa
- [ ] Marketplaces
- [ ] Steam Market
- [ ] Comparação
- [ ] Histórico
- [ ] Gráficos
- [ ] Dashboard
- [ ] Favoritos
- [ ] Alertas
- [ ] Notificações
- [ ] Configurações
- [ ] Listings
- [ ] Cache/coleta
- [ ] Falhas individuais de providers
- [ ] Banco
- [ ] Segurança
- [ ] Docker
- [ ] Performance básica
- [ ] Fluxos críticos
- [ ] Testes de integração
- [ ] Smoke tests
- [ ] Suíte completa sem falhas

## 23. Documentação final

Etapa de preparação da versão 1.0.

- [ ] README final
- [ ] Objetivo
- [ ] Funcionalidades
- [ ] Stack
- [ ] Estrutura real e final do projeto
- [ ] Arquitetura
- [ ] Diagrama de arquitetura
- [ ] Banco de dados
- [ ] Diagrama do banco
- [ ] Documentar a reprodução integral do esquema MySQL em novos ambientes antes do deploy
- [ ] Marketplaces
- [ ] Variáveis de ambiente
- [ ] Instalação
- [ ] Docker
- [ ] Testes
- [ ] Decisões arquiteturais
- [ ] Trade-offs
- [ ] Limitações das APIs externas

## 24. Deploy

Corresponde a **[ ] Deploy** no README.

- [ ] Definir infraestrutura
- [ ] Docker image
- [ ] MySQL de produção
- [ ] Secrets
- [ ] HTTPS
- [ ] Domínio, se utilizado
- [ ] Gunicorn
- [ ] Healthcheck
- [ ] Logs
- [ ] Backup
- [ ] Testes E2E/smoke
- [ ] Validar providers em produção
- [ ] Validar autenticação Steam em produção
- [ ] Validar banco
- [ ] Release Skinexa 1.0

## 25. Entrega / Portfólio

Etapa final de apresentação do projeto.

- [ ] Repositório limpo
- [ ] README finalizado
- [ ] Screenshots
- [ ] GIF/vídeo demonstrativo
- [ ] Diagrama de arquitetura
- [ ] Diagrama do banco
- [ ] Aplicação publicada
- [ ] GitHub organizado
- [ ] Explicação técnica do projeto
- [ ] Principais decisões arquiteturais
- [ ] Trade-offs
- [ ] Problemas encontrados e soluções
- [ ] Preparar explicação da arquitetura em camadas
- [ ] Preparar explicação das integrações externas
- [ ] Preparar explicação para entrevistas

---

# Após a versão 1.0

As etapas 26 a 30 continuam fora do escopo principal da primeira versão.

## 26. Novos marketplaces

Corresponde a **[ ] Novos marketplaces** em futuras versões do README.

- [ ] Consolidar contrato/padrão de provider
- [ ] Adicionar providers sem alterar o domínio central
- [ ] DMarket — avaliar
- [ ] BitSkins — avaliar
- [ ] Outros providers — avaliar
- [ ] Normalização
- [ ] Conversão monetária
- [ ] Persistência
- [ ] Testes

## 27. Histórico e Analytics avançados

Corresponde a **[ ] Histórico e analytics avançados** e **[ ] Insights de mercado**.

- [ ] Tendências
- [ ] Rankings
- [ ] Maior alta
- [ ] Maior queda
- [ ] Spread absoluto
- [ ] Spread percentual
- [ ] Indicadores
- [ ] Histórico avançado
- [ ] Insights baseados nos dados

## 28. Dashboard avançado

Corresponde a **[ ] Dashboard avançado**.

- [ ] Analytics avançados
- [ ] Rankings
- [ ] Insights
- [ ] Oportunidades de mercado
- [ ] Indicadores adicionais
- [ ] Personalização

## 29. Aplicativo mobile

Corresponde a **[ ] Aplicativo mobile**.

- [ ] Avaliar arquitetura
- [ ] Definir API necessária
- [ ] Interface mobile
- [ ] Integração com conta Skinexa

## 30. Push Notifications

Corresponde a **[ ] Push notifications**.

- [ ] Definir provider
- [ ] Permissões
- [ ] Alertas de preço
- [ ] Preferências
- [ ] Entrega
- [ ] Testes

---

## Regras de atualização deste roadmap

> **Estado atual:** desenvolvimento da etapa **6.3.3 — Enriquecimento e relacionamentos**. O baseline vigente e o histórico de execuções estão em [STATUS.md](STATUS.md).
>
> **Legenda:** `[x]` concluído conforme o progresso registrado; `[ ]` pendente. Etapas parcialmente concluídas mantêm seus subitens individuais. A execução de testes unitários não implica validação de concorrência ou idempotência no MySQL real.

Seguir o [fluxo de desenvolvimento](../AGENTS.md#fluxo-de-desenvolvimento).
Registrar progresso após a aprovação final explícita do desenvolvedor,
com base em conclusões comprovadas.

1. Preservar os checks históricos fornecidos pelo projeto; não desmarcar conquistas validadas.
2. Marcar `[x]` apenas após implementação, validação pertinente ao item e aprovação final.
3. Distinguir testes unitários de integração real, performance medida e garantias de concorrência.
4. Atualizar o resultado da regressão somente com a saída efetiva de `poetry run pytest`.
5. Não executar comandos SQL reais por meio do Codex; a execução fica com o usuário.
6. Manter o detalhamento operacional da etapa atual em [STATUS.md](STATUS.md).