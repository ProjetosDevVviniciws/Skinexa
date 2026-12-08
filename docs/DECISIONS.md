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

A consulta com extração direta de JSON examinava
aproximadamente 20111 entradas estimadas.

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

Status: Aceita. O wrapper por lote está implementado. A orquestração
operacional de coleções segue pendente.

### Decisão

Utilizar uma transação para cada lote de importação.

O wrapper utiliza `engine.begin()` e compartilha a `Connection`
com todas as operações do lote.

### Consequências

- Cada lote confirma ou reverte suas alterações.
- Lotes anteriores não são revertidos por falhas posteriores.
- O script operacional coordenará os retries.
- Idempotência deve ser validada antes de retries automáticos.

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