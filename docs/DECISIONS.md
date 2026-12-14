# Skinexa — Registro de Decisões Arquiteturais

Este documento registra decisões relevantes do projeto.

Novas decisões devem conter contexto, decisão,
justificativa, consequências e situação atual.

---

## ADR-001 — Escopo do produto

Status: Aceita

### Decisão

O produto prioriza o catálogo, a comparação e o
histórico de preços dos itens do Counter-Strike 2.

### Consequências

O Steam OpenID permanece como mecanismo de autenticação.
O Steam Community Market está previsto como fonte de preços.
Inventário pessoal e sincronização do Steam Inventory estão fora do escopo.

---

## ADR-002 — SQLAlchemy Core e arquitetura em camadas

Status: Aceita

### Decisão

Utilizar SQLAlchemy Core com consultas e persistência
organizadas na camada database/queries.

Services implementam regras de negócio.
Routes tratam HTTP.
Integrations tratam APIs externas.

### Consequências

Preservar SQL parametrizado e responsabilidades claras.

Não introduzir ORM declarativo por conveniência
sem uma decisão arquitetural específica.

---

## ADR-003 — Identidade comercial do catálogo

Status: Aceita

### Decisão

Identificar itens comerciais por:

(app_id, nome_mercado)

Utilizar identificadores externos para resolver
relacionamentos entre variantes e agrupamentos.

### Consequências

Várias variantes comerciais podem compartilhar
um mesmo skin_id externo.

---

## ADR-004 — Coleções e relacionamentos normalizados

Status: Aceita

### Decisão

Representar coleções e associações em tabelas
relacionais específicas.

Utilizar:

- colecoes_catalogo
- itens_colecoes_catalogo

A exclusividade por skin_id é uma regra de negócio
que precisa de proteção transacional.

### Consequências

A remoção do campo legado `colecao` depende de uma revisão do esquema e
dos consumidores, sob o gerenciamento manual do banco.

---

## ADR-005 — Colunas geradas para origem e skin_id

Status: Implementada manualmente no MySQL de desenvolvimento.
A reprodução integral do esquema antes do deploy segue pendente.

### Problema

No `EXPLAIN` de referência, a consulta com extração direta de JSON
apresentava estimativa de 20.111 entradas.

### Decisão

Criar colunas geradas virtuais:

- `fonte_origem VARCHAR(50)` com `COLLATE utf8mb4_bin`.
- `skin_id_origem VARCHAR(150)` com `COLLATE utf8mb4_bin`.

Criar índice composto:

idx_itens_catalogo_origem_skin
(app_id, fonte_origem, skin_id_origem)

### Resultado

A consulta de referência passou a utilizar o índice,
com estimativa de 10 entradas examinadas.

### Limitações

Ainda não foram validados os bloqueios reais,
os deadlocks ou os tempos de execução em carga.

---

## ADR-006 — Transações independentes por lote

Status: Aceita. O importador relacional e o wrapper transacional para
lotes preparados estão implementados e cobertos por testes automatizados.
A recuperação de desconexões na abertura da transação foi implementada
na Tarefa 008B. A Tarefa 008C implementou a reconciliação de
`COMMIT` incerto por leitura independente.

### Decisão

Utilizar uma transação para cada lote de importação.

A camada operacional valida e ordena o conjunto completo antes de
dividi-lo. O serviço recebe lotes já preparados por
`importar_lote_colecoes_preparadas_csgo_api_transacional()`. O wrapper
utiliza `engine.begin()` e compartilha a `Connection` com todas as
operações do lote.

### Consequências

- O wrapper chama `commit()` explicitamente após o processamento e distingue falhas nessa chamada de falhas na liberação da conexão. Uma exceção no processamento aciona o rollback.
- Lotes anteriores não são revertidos por falhas posteriores.
- A camada operacional permite até três tentativas totais por lote para
  os códigos 2006 e 2013 do PyMySQL na abertura da transação. Usa
  `engine.dispose()` antes de repetir quando o SQLAlchemy não sinaliza
  a invalidação da conexão.
- A camada operacional reconcilia desconexões previstas na chamada a
  `commit()` com uma leitura independente no mesmo destino, após a
  liberação bem-sucedida da conexão de escrita. A coincidência comprova
  o estado persistido observado. A premissa operacional é de um único
  escritor. Os critérios de reconciliação e contabilização estão em
  [IMPORTS.md](IMPORTS.md#reconciliação-de-commit-incerto).

---

## ADR-007 — Operações SQL sob controle do usuário

Status: Aceita

### Decisão

O usuário gerencia o esquema pelo MySQL Workbench e executa os comandos
no banco real. O Codex pode preparar ou revisar o SQL para execução
manual, conforme a [política do banco](DATABASE.md).

### Consequências

Alterações de esquema dependem de revisão,
execução manual e validação posterior.

---

## ADR-008 — Estratégia incremental de testes e validação do banco de dados

Status: Aceita

### Contexto

O Skinexa usa MySQL/InnoDB, Pytest e transações por lote na importação
de coleções.

### Decisão

A etapa 6.3.3 prioriza o fluxo operacional e a validação com Pytest,
mocks, SQLite temporário quando aplicável e revisão estática de SQL,
transações, índices e constraints. A infraestrutura dedicada para
integração e concorrência no MySQL fica fora do planejamento imediato.

### Justificativa

A implementação incremental concentra a validação atual nos contratos,
nas regras de negócio e nas fronteiras transacionais cobertas pela
suíte. As verificações que dependem do InnoDB ficam registradas em
[TESTING.md](TESTING.md).

### Consequências

Bloqueios, deadlocks, isolamento efetivo e comportamento concorrente
do InnoDB permanecem sem validação empírica específica. Reavaliar esta
decisão na estabilização, antes de habilitar múltiplos escritores.

---

## Modelo para futuras decisões

### ADR-XXX — Título

Status: Proposta | Aceita | Substituída

#### Contexto

Descrever o problema.

#### Decisão

Descrever a solução escolhida.

#### Justificativa

Explicar os motivos.

#### Consequências

Documentar benefícios, limitações e riscos.

#### Validação

Indicar testes, consultas ou evidências reais.