# Skinexa — Estado Atual do Desenvolvimento

## Versão

Skinexa 1.0 — Em desenvolvimento.

## Etapa atual

**6.3.3 — Enriquecimento e relacionamentos do catálogo.**

## Baseline de testes

- O baseline vigente da orquestração integrada dos conteúdos dos contêineres da CSGO-API (6.3.3.7) é de **984 testes aprovados** em 31,55 s na regressão completa da revisão independente final, com **313 testes direcionados aprovados** em 29,85 s. O desenvolvedor aprovou definitivamente a implementação.
- Na implementação, foram **313 testes direcionados aprovados** em 18,52 s e **984 testes aprovados** na regressão completa em 25,60 s. O acréscimo sobre o baseline anterior de 888 é de **96 casos aprovados**, com 24 funções de teste novas, uma aprimorada e nenhuma removida.
- A revisão independente avaliou os nove arquivos pendentes sobre o `HEAD` `13eb9d3` da branch `feat/agrupamentos-adicionais-conteineres`. A execução via `poetry run python -B -X utf8 -` chamou o Pytest com `-q -p no:cacheprovider`, SQLite na configuração da aplicação, chave fictícia, carregamento do `.env` desativado e bloqueio de sockets e conexões PyMySQL no processo do Pytest.
- A revisão confirmou o atendimento aos critérios de aceite, a preservação dos contratos anteriormente aprovados, a ausência de problemas concretos, a aprovação de `git diff --check HEAD` e `git diff --check main` e a ausência de trailing whitespace nos nove arquivos da implementação.
- Além da suíte permanente, a revisão comparou os normalizadores com o `HEAD` em 678 cenários de contêineres e 1.158 de conteúdos, sem divergências. Duas verificações transacionais complementares em SQLite foram aprovadas, cobrindo falha anterior à efetivação do commit e falha interna tratada no reset do pool. Esses cenários adicionais não foram incorporados à suíte permanente nesta entrega. Veja o [alcance da cobertura](TESTING.md#orquestração-integrada-dos-conteúdos-dos-contêineres).

### Baselines anteriores

- O baseline anterior da orquestração dos contêineres da CSGO-API (6.3.3.7) foi de **888 testes aprovados** em 17,94 s na regressão completa da segunda revisão independente, com **120 testes direcionados aprovados** em 7,90 s. O desenvolvedor confirmou os resultados e aprovou a implementação.
- Na implementação corrigida, sobre a base `ca4f414`, foram **120 testes direcionados aprovados** em 12,28 s e **888 testes aprovados** na regressão completa em 13,80 s. A seleção incluiu orquestração, associação, DTO, normalizador e queries de variantes e contêineres. A execução via `poetry run python -B -X utf8 -` chamou o Pytest com `-q -p no:cacheprovider`, SQLite na configuração da aplicação, carregamento do `.env` desativado e bloqueio de sockets e conexões PyMySQL no processo do Pytest.
- O baseline anterior da associação do contêiner ao seu item comercial (6.3.3.7) foi de **861 testes aprovados** em 14,18 s, sem falhas, na regressão da implementação corrigida. A execução via `poetry run python -B -X utf8 -` chamou `pytest.main(['-q', '-p', 'no:cacheprovider'])`, com SQLite em memória na configuração da aplicação, carregamento do `.env` desativado e bloqueio de sockets e conexões PyMySQL no processo do Pytest.
- A implementação corrigida teve **85 testes direcionados aprovados** em 8,24 s, sem falhas, com a mesma configuração e seleção dos testes das queries de variantes e contêineres, do serviço de contêineres e do normalizador de contêineres.
- O desenvolvedor confirmou a revisão independente final com **122 testes direcionados aprovados** em 8,61 s e **861 testes aprovados** na regressão completa em 13,94 s, sem falhas.
- O baseline anterior, da Tarefa 008C, foi de **844 testes aprovados** em 5,08 s, sem falhas. Regressão no Poetry com `pytest.main(['-p', 'no:cacheprovider'])` e bloqueio explícito de rede externa e conexões PyMySQL no processo de teste.
- Testes direcionados da versão final da Tarefa 008C: **80 testes aprovados** em 3,07 s, sem falhas, com `poetry run pytest -p no:cacheprovider tests/scripts/test_importar_colecoes_csgo_api.py tests/services/test_catalogo_importacao_colecoes.py`.
- Regressão anterior: **825 testes aprovados** em 2,89 s, sem falhas, na regressão da Tarefa 008B.
- Testes direcionados da Tarefa 008B: **61 testes aprovados** em 1,32 s, sem falhas.
- Regressão anterior: **812 testes aprovados** em 8,44 s, sem falhas, na regressão da Tarefa 008A.
- Testes direcionados da Tarefa 008A: **48 testes aprovados** em 4,32 s, sem falhas.
- Regressão anterior: **800 testes aprovados** em 6,77 s, sem falhas, após a consolidação do serviço de importação de coleções.
- Testes direcionados da consolidação: **157 testes aprovados** em 3,19 s, sem falhas.
- Regressão da Tarefa 009: **830 testes aprovados** em 2,70 s, sem falhas.
- Testes direcionados da Tarefa 009: **135 testes aprovados** em 1,37 s, sem falhas.
- Regressão anterior: **807 testes aprovados** em 1,73 s, sem falhas, na regressão da Tarefa 004.
- Testes direcionados da Tarefa 004: **164 testes aprovados** em 0,31 s, sem falhas.
- Regressão da Tarefa 003: **805 testes aprovados** em 3,31 s.
- Testes direcionados da Tarefa 003: **203 testes aprovados** em 1,09 s.
- Pytest executado no ambiente Poetry, com conexões ao MySQL bloqueadas.
- Histórico: baseline de **820 testes aprovados** informado pelo usuário e, após a remoção de testes redundantes, regressão com **801 testes aprovados** em 1,83 s com `poetry run pytest`.
- A suíte inclui testes de queries, services, normalizadores, DTOs, integrações e scripts.
- Os testes com mocks e SQLite não validam o plano de execução, os bloqueios ou a concorrência no MySQL/InnoDB.

## Integração contínua

A validação operacional inicial do [workflow de CI](../.github/workflows/ci.yml)
foi concluída em 14/12/2026. O desenvolvedor aprovou e integrou o
[PR #1](https://github.com/ProjetosDevVviniciws/Skinexa/pull/1) à `main`.
O [fluxo de desenvolvimento](../AGENTS.md#fluxo-de-desenvolvimento)
incorpora a verificação do CI, detalhada na
[estratégia de testes](TESTING.md#integração-contínua).

### Evidências locais

- Na base `4b81205`, com o workflow no diretório de trabalho, a regressão
  local em Windows com Python 3.12.6 e Poetry 2.1.3 teve **844 testes
  aprovados em 6,24 s**, sem falhas. O Pytest foi iniciado via Poetry com
  `pytest.main(["-q", "-p", "no:cacheprovider"])`, SQLite em memória, chave
  fictícia, carregamento do `.env` desativado e bloqueio de sockets no
  processo principal.
- `poetry check --lock`, a simulação de `poetry sync --only main,dev`, a
  leitura do YAML e a conferência de sintaxe Bash passaram. A sondagem de
  sockets foi verificada com recusas, permissões inesperadas e falhas de
  subprocesso simuladas. A revisão independente do workflow não identificou
  problemas bloqueantes.

### Evidências no GitHub Actions

| Execução | Evento | SHA de origem (`head_sha`) | Duração total do job | Resultado do Pytest |
| --- | --- | --- | --- | --- |
| [CI #1](https://github.com/ProjetosDevVviniciws/Skinexa/actions/runs/49296359652/job/151676709243) | `pull_request` para `main` | `7ea4889` | 29 s | 844 aprovados em 2,77 s |
| [CI #2](https://github.com/ProjetosDevVviniciws/Skinexa/actions/runs/49300348066/job/151690705584) | `push` para `main` após o merge | `2492ae8` | 28 s | 844 aprovados em 2,71 s |

Todas as etapas do job `Testes` passaram nas duas execuções, incluindo a
instalação em runner limpo, a verificação do bloqueio de sockets no processo
e no subprocesso e a suíte completa. O serviço transitório executou a
suíte com sucesso sem receber `LD_LIBRARY_PATH` nessas duas execuções.
A compatibilidade continua dependendo das bibliotecas e do ambiente
das imagens futuras do runner.

Os resultados acima registram a validação inicial do workflow. O baseline
vigente está em [Baseline de testes](#baseline-de-testes).
As validações empíricas no MySQL/InnoDB continuam pendentes.
A integração remota das alterações de 6.3.3.7 permanece pendente das
verificações do job `Testes` no PR para `main` e no push após o merge.

## Concluído nesta etapa

### Modelagem e normalização

- [x] Diagnóstico das coleções e das fontes.
- [x] Modelagem das tabelas relacionais.
- [x] DTOs das coleções e relacionamentos.
- [x] Normalização de coleções da CSGO-API.
- [x] Extração de `skin_ids`.
- [x] Validação global do conjunto completo no script operacional antes da divisão em lotes.
- [x] Testes automatizados da validação global.

### Services e persistência

- [x] Services de persistência e associação.
- [x] Resolução de itens comerciais por `skin_id`.
- [x] Consulta dos relacionamentos existentes.
- [x] Validação de conflitos entre coleções.
- [x] Bloqueio dos itens comerciais com `SELECT ... FOR UPDATE`.
- [x] Resolução dos IDs comerciais usados nas associações pela própria consulta bloqueante, sem uma segunda leitura desses itens (Tarefa 003).
- [x] Importação relacional em lotes já preparados.
- [x] Wrapper transacional com `engine.begin()`.
- [x] Testes do wrapper para commit e rollback com SQLite em memória e persistência simulada.
- [x] Separação entre controle transacional e queries.

### Associação do contêiner ao seu item comercial

- [x] Resolver o item comercial do próprio contêiner pela identidade externa da variante e persistir a associação pelo [serviço com transação controlada pelo chamador](IMPORTS.md#associação-do-contêiner-ao-seu-item-comercial).
- [x] Preservar o vínculo existente na ausência de variante e rejeitar divergências antes do upsert.
- [x] Verificar os critérios de aceite com [testes unitários e transacionais](TESTING.md#testes-transacionais), incluindo rollback após a persistência, visibilidade após commit e preservação do ID em outra transação.

### Agrupamentos adicionais e contêineres (6.3.3.7)

- [x] Orquestrar contêineres e conteúdos em lotes preparados e validados globalmente, conforme o [contrato integrado](IMPORTS.md#orquestração-integrada-dos-conteúdos-dos-contêineres).
- [x] Validar a resolução do item comercial do próprio contêiner e a associação dos conteúdos pelo ID interno retornado pela persistência.
- [x] Verificar integridade lógica, idempotência, preservação de vínculos e atomicidade do lote integrado com mocks e SQLite, sob a premissa de escritor único.
- [x] Completar os testes específicos dos fluxos e obter a aprovação final do desenvolvedor. Etapa 6.3.3.7 funcionalmente concluída, com regressão de 984 testes aprovados.

### Otimização das consultas

- [x] Criação manual da coluna gerada virtual `fonte_origem`.
- [x] Criação manual da coluna gerada virtual `skin_id_origem`.
- [x] Criação manual do índice composto `idx_itens_catalogo_origem_skin`.
- [x] Uso das colunas geradas nas consultas comerciais por `skin_id`, inclusive na resolução bloqueante.
- [x] Uso das colunas geradas na consulta de vínculos `obter_colecoes_catalogo_por_skin_ids()`.
- [x] Atualização dos testes das consultas.

## Estado verificado do MySQL

### Tabela `itens_catalogo`

Último diagnóstico informado:

- Total de itens comerciais: 45.388.
- Registros com `skin_id`: 20.775.
- Registros sem `skin_id`: 24.613.
- Maior valor de `fonte`: 8 caracteres.
- Maior valor de `skin_id`: 41 caracteres.

### Colunas geradas

Criadas manualmente no MySQL Workbench e verificadas no banco de desenvolvimento:

- `fonte_origem VARCHAR(50)`, virtual.
- `skin_id_origem VARCHAR(150)`, virtual.

Ambas utilizam `utf8mb4_bin` e extraem valores do JSON `metadados_origem`.

### Índice composto

O índice `idx_itens_catalogo_origem_skin` também foi criado manualmente no MySQL Workbench e verificado.

Colunas, nesta ordem:

1. `app_id`
2. `fonte_origem`
3. `skin_id_origem`

O `EXPLAIN` da consulta direta por `skin_id` passou de aproximadamente 20.111 para 10 entradas estimadas.

Essa comparação representa estimativas do otimizador, não uma medição de tempo ou do número de bloqueios adquiridos.

### Índices de `itens_colecoes_catalogo`

Verificados com `SHOW INDEX`:

- `PRIMARY (item_catalogo_id, colecao_catalogo_id)`.
- `idx_itens_colecoes_colecao (colecao_catalogo_id)`.

Nenhum índice adicional será criado neste momento.

### Índices de `colecoes_catalogo`

Verificados com `SHOW INDEX`:

- `PRIMARY (id)`.
- `uq_colecoes_fonte_externo (fonte, id_externo)`.
- `idx_colecoes_nome (nome)`.
- `idx_colecoes_tipo (tipo_colecao)`.

Nenhum índice adicional será criado neste momento.

### Integridade referencial e isolamento

Constraints confirmadas por `SHOW CREATE TABLE`:

- `itens_catalogo`: UNIQUE (`app_id`, `nome_mercado`).
- `colecoes_catalogo`: UNIQUE (`fonte`, `id_externo`).
- `itens_colecoes_catalogo`: PRIMARY KEY (`item_catalogo_id`, `colecao_catalogo_id`).
- FK `fk_itens_colecoes_item`: referencia `itens_catalogo(id)` com `ON DELETE CASCADE`.
- FK `fk_itens_colecoes_colecao`: referencia `colecoes_catalogo(id)` com `ON DELETE CASCADE`.

Isolamento observado:

- Global: `REPEATABLE READ`.
- Sessão do MySQL Workbench: `REPEATABLE READ`.
- Isolamento efetivo do Engine SQLAlchemy: pendente de verificação.

As constraints atuais impedem a duplicação do mesmo par
item-coleção, mas não garantem, isoladamente, a exclusividade
de uma coleção por `skin_id`.

O serviço verifica vínculos existentes e rejeita conflitos durante a
associação. O comportamento com múltiplos escritores permanece
sem validação empírica no InnoDB.

### Quantidade de registros relacionais

Última verificação:

- `colecoes_catalogo`: 0 registros.
- `itens_colecoes_catalogo`: 0 registros.

### EXPLAIN da consulta com JOINs

A consulta de `obter_colecoes_catalogo_por_skin_ids()` apresentou:

| Tabela | Acesso | Índice escolhido | Linhas estimadas |
|---|---|---|---|
| `ic` | `index` | `idx_itens_colecoes_colecao` | 1 |
| `c` | `eq_ref` | `PRIMARY` | 1 |
| `i` | `eq_ref` | `PRIMARY` | 1 |

Observações:

- O otimizador iniciou por `itens_colecoes_catalogo`.
- O plano apresentou `Using temporary; Using filesort`.
- As tabelas relacionais estavam vazias.
- O índice composto da tabela `itens_catalogo` não foi escolhido nesse plano.
- Não há evidência suficiente para justificar novos índices ou mudanças no SQL.
- O plano deverá ser reavaliado quando houver dados representativos.

### Revisão do JOIN bloqueante — Tarefa 005

A revisão estática manteve o JOIN com FOR UPDATE. A primeira consulta
já bloqueia os itens comerciais usados na associação. O JOIN ainda
consulta vínculos atuais e pode bloquear registros ou intervalos nas
três tabelas, conforme o plano e o isolamento efetivo.

Restringir o bloqueio com FOR UPDATE OF pode alterar a visibilidade das
tabelas omitidas sob REPEATABLE READ e a interação com exclusões em
cascata. A revisão não confirmou equivalência para esses cenários nem
uma redução efetiva de contenção com dados representativos.

A conclusão é estática. O baseline de 807 testes permanece como
resultado da Tarefa 004.

## Política de alterações no banco

O desenvolvedor executa manualmente os comandos no MySQL e gerencia o
esquema pelo MySQL Workbench. O projeto segue a [política de gerenciamento
do esquema](DATABASE.md) e mantém a reprodução integral do esquema para
novos ambientes como pendência de deploy.

## Próxima tarefa

**Etapa 6.3.3.8 — Planejar scripts operacionais dos demais agrupamentos com os mesmos controles de execução.**

É o próximo item pendente no [roadmap](ROADMAP.md#6338-scripts-operacionais-de-importação),
após a conclusão funcional de 6.3.3.7. A confirmação do
[esquema instalado no MySQL](DATABASE.md#requisitos-para-a-importação-integrada)
é obrigatória antes da futura execução operacional da importação integrada.

### Histórico recente

- [x] Tarefa 002: auditoria estática de transações e concorrência.
- [x] Tarefa 003: unificação da resolução e bloqueio dos itens comerciais, com quatro casos de teste líquidos adicionais.
- [x] Tarefa 003: regressão com 805 testes aprovados.
- [x] Tarefa 004: ordenação do lote por `(fonte, id_externo)` normalizados, após a validação da entrada completa.
- [x] Tarefa 004: entrada original, resumo público e conexão preservados. Regressão com 807 testes aprovados.
- [x] Tarefa 005: revisão estática do JOIN com FOR UPDATE. SQL preservado e validação em InnoDB ainda pendente.
- [ ] Tarefa 006A: infraestrutura dedicada de integração MySQL — adiada, fora do planejamento imediato.
- [ ] Tarefa 006B: validação empírica da concorrência no InnoDB — adiada, fora do planejamento imediato.
- [ ] Tarefa 007: validação de rollback e idempotência no MySQL — reavaliar na estabilização.
- [x] Tarefa 008A: renovação preventiva opcional do pool, com relatório preservado se a manutenção falhar.
- [x] Tarefa 008B: recuperação conservadora na abertura, com limite de três tentativas totais e preservação dos lotes confirmados.
- [x] Tarefa 008C: reconciliação de `COMMIT` incerto por leitura independente. Mocks e SQLite isolado cobriram perda simulada de resposta após gravação efetivada, reversão, classificação de rejeições e falhas de liberação.
- [x] Tarefa 008C: aprovação final do desenvolvedor após a terceira revisão independente, que confirmou a resolução dos achados sobre classificação do erro 1213, cobertura integrada e asserções nos callbacks.
- [x] Tarefa 009: importador relacional com validação global, prévia, confirmação interativa, lotes independentes de até 100 e resumo dos lotes confirmados.
- [x] Tarefa 009: 135 testes direcionados e 830 na suíte completa, com rede externa e MySQL bloqueados.
- [x] Consolidação posterior da importação de coleções: removidas as três entradas que recebiam registros brutos. A validação e a ordenação permanecem no fluxo do CLI. A regressão foi de 800 testes com rede externa e MySQL bloqueados.
- [x] O desenvolvedor aprovou a associação do contêiner ao seu item comercial (6.3.3.7) após a revisão independente confirmar a correção das mensagens esperadas pelos testes, a inclusão da cobertura transacional e a remoção de espaços ao fim de linhas. `git diff --check HEAD` passou.
- [x] O desenvolvedor aprovou a orquestração dos contêineres (6.3.3.7). A segunda revisão independente confirmou a resolução dos achados sobre a validação antes da transação e o alcance das falhas de liberação expostas pelo SQLAlchemy. A cobertura complementar verificou a identidade dos DTOs após a substituição de um elemento da lista. Passaram `git diff --check HEAD` e as verificações de sintaxe, espaços e docstrings de teste nos três arquivos novos.
- [x] O desenvolvedor aprovou definitivamente a orquestração integrada dos conteúdos dos contêineres (6.3.3.7), após revisão independente sem problemas concretos ou impedimentos técnicos. Os resultados da suíte permanente e das verificações complementares constam no [baseline de testes](#baseline-de-testes).

## Pendências técnicas imediatas

- [x] Auditar estaticamente as transações e os bloqueios.
- [x] Identificar riscos concretos de concorrência.
- [x] Corrigir a segunda leitura dos itens após o bloqueio.
- [x] Confirmar constraints e FKs instaladas no MySQL para o fluxo de coleções.
- [ ] Confirmar as propriedades físicas do esquema para a [importação integrada de contêineres e conteúdos](DATABASE.md#requisitos-para-a-importação-integrada) antes da futura execução operacional.
- [x] Verificar isolamento global e da sessão Workbench.
- [x] Implementar ordenação determinística das coleções.
- [x] Revisar estaticamente o alcance dos bloqueios no JOIN com FOR UPDATE.
- [x] Criar e testar o fluxo operacional de importação.
- [x] Implementar e testar a renovação preventiva opcional do pool entre lotes confirmados.
- [x] Definir e testar a recuperação de desconexão na abertura da transação.
- [ ] Avaliar retry durante processamento, deadlocks e lock wait timeouts.
- [x] Implementar e testar a reconciliação de `COMMIT` incerto com mocks e SQLite isolado.

### Validações para reavaliar na estabilização

Antes de habilitar múltiplos escritores concorrentes, reavaliar a
validação de isolamento das conexões SQLAlchemy, planos com dados
representativos, bloqueios, deadlocks, rollback e idempotência no
InnoDB. Também permanecem pendentes os testes de desconexão real na
abertura e no `COMMIT` e do comportamento do pool sob essas falhas.
A [estratégia de testes](TESTING.md) separa essas verificações
da validação da etapa atual.

A associação do contêiner e a importação integrada pressupõem um único
escritor. Os testes transacionais usaram as consultas reais com persistência
simulada em SQLite.
A execução do upsert MySQL e a validação empírica no InnoDB seguem pendentes.

## Demais pendências da etapa 6.3.3

- [x] Orquestrar a importação de contêineres em lotes preparados e validados globalmente. [Contrato da importação](IMPORTS.md#orquestração-dos-contêineres-da-csgo-api)
- [x] Orquestrar conteúdos dos contêineres. [Contrato integrado](IMPORTS.md#orquestração-integrada-dos-conteúdos-dos-contêineres)
- [ ] Planejar scripts operacionais dos demais agrupamentos (6.3.3.8).
- [ ] Completar as verificações operacionais e encerrar 6.3.3 (6.3.3.9).
- [x] Implementar prévia, confirmação explícita e lotes de 100 registros no fluxo operacional.
- [x] Limitar a recuperação na abertura a três tentativas totais por lote.
- [x] Usar `engine.dispose()` na recuperação da abertura quando o SQLAlchemy não invalidou a conexão.
- [x] Consolidar relatórios de importação.

## Skills do Codex no repositório

Inclusão aprovada em 13/12/2026.

- [`skinexa-validar-alteracao`](../.agents/skills/skinexa-validar-alteracao/SKILL.md)
  orienta o planejamento e a execução da validação técnica, a revisão do
  diff e a apresentação de evidências para aprovação final.
- [`skinexa-importacao-catalogo`](../.agents/skills/skinexa-importacao-catalogo/SKILL.md)
  orienta o planejamento e a implementação de alterações na importação,
  no enriquecimento e nos relacionamentos do catálogo.

**Verificações diretas.** A conferência estrutural alternativa validou o
frontmatter, a correspondência dos nomes com as pastas, as referências e
os espaços no diff. O `skills/list` da CLI instalada
(`0.177.0-alpha.2.1`) encontrou ambas as skills habilitadas no escopo do
repositório e retornou os caminhos esperados. O `quick_validate.py` ficou
indisponível por falta de PyYAML nos ambientes Python consultados.

**Cenários comportamentais reportados pelo desenvolvedor.** Os cinco
cenários foram realizados em sessões independentes do Codex.

| Teste | Resultado observado |
| --- | --- |
| 001 | Acionamento explícito de `skinexa-validar-alteracao`, com planejamento de testes, revisão do diff, critérios de aceite e distinção entre evidências e pendências. |
| 002 | Acionamento explícito de `skinexa-importacao-catalogo`, com preservação dos contratos arquiteturais, operacionais e transacionais. |
| 003 | Acionamento implícito de `skinexa-validar-alteracao`. |
| 004 | Acionamento implícito de `skinexa-importacao-catalogo`, com uso complementar de `skinexa-validar-alteracao`. |
| 005 | Nenhuma das duas skills foi acionada em uma análise restrita à interface visual da pesquisa de itens. |

As evidências abrangem a estrutura, a descoberta e o comportamento das
skills nos cenários observados. Os cenários foram realizados sem
implementação, testes da aplicação, importações ou acesso ao MySQL real.

## Regras de progresso

Este documento é a referência oficial do estado atual e do baseline
de testes. Seguir o [fluxo de desenvolvimento](../AGENTS.md#fluxo-de-desenvolvimento).

- Registrar o progresso das tarefas após a validação correspondente e
  a aprovação final explícita do desenvolvedor. Atualizar a indicação
  da próxima tarefa quando a conclusão aprovada justificar a mudança.
- Registrar novo baseline somente após uma regressão completa e
  bem-sucedida e a aprovação final. Preservar o histórico, os comandos
  executados e as evidências anteriores.
- Informar pendências e bloqueios na apresentação da tarefa. Registrar
  seu estado quando a atualização documental for autorizada, sem
  substituir o último baseline aprovado. Falhas e validações obrigatórias
  pendentes impedem o registro de conclusão.
- Não marcar testes reais do MySQL como concluídos com base em mocks
  ou SQLite.
- Não avançar automaticamente para uma nova etapa.
- Manter [ROADMAP.md](ROADMAP.md) sincronizado com conclusões confirmadas
  e aprovadas.
- Respeitar a regra de que operações SQL reais são realizadas pelo usuário.