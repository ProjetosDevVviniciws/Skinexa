# Skinexa — Banco de Dados

## Tecnologia

- MySQL 8
- Engine InnoDB
- SQLAlchemy Core
- Consultas SQL parametrizadas

## Responsabilidade pelas alterações

O desenvolvedor executa manualmente os comandos no MySQL real.
O Codex pode preparar e revisar SQL para execução manual.

## Catálogo comercial

### itens_catalogo

Armazena itens comerciais do Counter-Strike 2.

Identidade comercial:

UNIQUE (app_id, nome_mercado)

Campos importantes:

- id
- app_id
- nome_mercado
- nome_exibicao
- tipo_item
- metadados_origem
- colecao (campo legado, ainda existente)
- fonte_origem (coluna gerada)
- skin_id_origem (coluna gerada)

A coluna `colecao` legada não deve ser removida
automaticamente.

## Metadados externos

`metadados_origem` é uma coluna JSON nativa do MySQL.

A CSGO-API pode fornecer:

- fonte
- skin_id
- outros metadados filtrados da origem

As colunas geradas abaixo foram criadas manualmente no MySQL Workbench
e verificadas no banco de desenvolvimento:

- `fonte_origem VARCHAR(50)`, virtual, com `COLLATE utf8mb4_bin`.
- `skin_id_origem VARCHAR(150)`, virtual, com `COLLATE utf8mb4_bin`.

As expressões utilizam JSON_UNQUOTE e JSON_EXTRACT
sobre metadados_origem.

## Índice composto

O índice `idx_itens_catalogo_origem_skin` foi criado manualmente no
MySQL Workbench e verificado no banco de desenvolvimento. Ele contém
`(app_id, fonte_origem, skin_id_origem)`, nessa ordem.

Finalidade:

- Resolver variantes comerciais por skin_id.
- Reduzir o custo de consultas.
- Auxiliar consultas com SELECT ... FOR UPDATE.
- Evitar varreduras amplas causadas pelos filtros JSON.

Diagnóstico anterior:

EXPLAIN antes: rows = 20111
EXPLAIN depois: rows = 10

Esses números são estimativas do otimizador,
não tempos medidos nem quantidades reais de bloqueios.

## Coleções

### colecoes_catalogo

Identifica coleções externas.

Identidade única:

(fonte, id_externo)

### itens_colecoes_catalogo

Relaciona itens comerciais às coleções.

Chave primária composta:

(item_catalogo_id, colecao_catalogo_id)

Índice adicional:

idx_itens_colecoes_colecao

### Integridade referencial

A tabela `itens_colecoes_catalogo` possui duas chaves estrangeiras:

- `fk_itens_colecoes_item`: referencia `itens_catalogo(id)`.
- `fk_itens_colecoes_colecao`: referencia `colecoes_catalogo(id)`.

Ambas utilizam `ON DELETE CASCADE`.

A chave primária composta impede duplicações do mesmo
relacionamento item–coleção, mas não garante exclusividade
de coleção por `skin_id`.

Essa exclusividade é atualmente tratada pelos services,
com validação de conflitos e bloqueios transacionais.

### Isolamento transacional

Na última inspeção do MySQL:

- Isolamento global: `REPEATABLE READ`.
- Isolamento da sessão MySQL Workbench: `REPEATABLE READ`.

O isolamento efetivo das conexões SQLAlchemy ainda precisa
ser confirmado nos testes de integração.

## Outros agrupamentos

### conteineres_catalogo

Representa contêineres e agrupamentos comerciais
conforme a modelagem existente.

### conteudos_conteineres_catalogo

Representa conteúdos associados aos contêineres.

Confirme colunas, chaves e constraints no esquema instalado antes de
documentar definições além das verificadas.

## Consultas por skin_id

Funções relevantes:

- `obter_itens_catalogo_ids_por_skin_ids()`: consulta os IDs comerciais sem bloqueio.
- `resolver_itens_catalogo_por_skin_ids_com_bloqueio()`: resolve os IDs comerciais por `skin_id` utilizando `SELECT ... FOR UPDATE`.
- `bloquear_itens_catalogo_por_skin_ids()`: usa a resolução bloqueante e retorna uma lista de IDs únicos e ordenados.
- `obter_colecoes_catalogo_por_skin_ids()`: consulta os vínculos existentes com coleções utilizando `JOIN ... FOR UPDATE`.

As consultas utilizam as colunas geradas `fonte_origem` e
`skin_id_origem` para identificar os itens comerciais da CSGO-API.

A associação de coleções utiliza diretamente os IDs retornados
pela consulta bloqueante, evitando uma segunda leitura sem bloqueio.

## Transações

- Uma transação por lote de importação.
- A mesma `Connection` atende ao bloqueio, à leitura e à persistência de coleções.
- O wrapper confirma o lote ao concluir com sucesso e reverte o lote quando uma exceção interrompe o processamento.
- As queries da importação recebem a conexão do chamador e deixam a transação sob seu controle.

## Concorrência

A utilização de SELECT ... FOR UPDATE não substitui
a necessidade de testes reais no InnoDB.

Ainda devem ser verificados:

- Ordem efetiva de aquisição de bloqueios.
- Planos de execução das queries.
- Bloqueios de registros e intervalos.
- Deadlocks.
- Inserções concorrentes.
- Ausência de vínculos na primeira importação.
- Efeito do nível de isolamento.
- Integridade após tentativas repetidas.

## Estado atual

Na última verificação:

- itens_catalogo: 45388 registros.
- colecoes_catalogo: 0 registros.
- itens_colecoes_catalogo: 0 registros.

O EXPLAIN dos JOINs começou por itens_colecoes_catalogo,
que estava vazia. Não usar esse resultado como prova
de desempenho com as tabelas populadas.

## Gerenciamento do esquema do banco de dados

O desenvolvedor gerencia o esquema manualmente pelo MySQL Workbench.
O projeto não utiliza migrações SQL automatizadas.

Toda mudança de esquema deve:

1. Ter justificativa técnica.
2. Ser registrada na documentação técnica versionada no Git.
3. Ser revisada antes da execução.
4. Prever cuidados com dados existentes.
5. Ser executada manualmente pelo usuário.
6. Ser validada com consultas de inspeção.
7. Ser refletida nos testes pertinentes.

A documentação técnica registra o esquema verificado e deve ser
mantida em Git. A reprodução integral do esquema em novos ambientes
ainda precisa ser documentada antes do deploy.