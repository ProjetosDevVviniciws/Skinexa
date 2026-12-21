# Skinexa — Estratégia de Testes

## Ferramenta

Pytest, executado pelo Poetry.

## Baseline

O baseline vigente e o histórico das regressões estão em
[STATUS.md](STATUS.md#baseline-de-testes). Registrar novo baseline
após uma execução completa e bem-sucedida e a aprovação final do
desenvolvedor, conforme o [fluxo de desenvolvimento](../AGENTS.md#fluxo-de-desenvolvimento).
O resultado indica o que foi exercitado pela suíte e não mede cobertura
nem comprova comportamento em produção.

## Comandos

Suíte completa:

```powershell
poetry run pytest
```

Testes específicos:

```powershell
poetry run pytest tests/database/test_itens_catalogo.py -v
```

Testes do serviço e do CLI de importação de coleções:

```powershell
poetry run pytest tests/services/test_catalogo_importacao_colecoes.py tests/scripts/test_importar_colecoes_csgo_api.py -v
```

## Integração contínua

O [workflow de CI](../.github/workflows/ci.yml) executa a suíte completa com
`poetry run pytest` em um runner `ubuntu-24.04`, em pushes para `main` e em
pull requests destinados a `main`.

A instalação usa Python 3.12 e Poetry 2.1.3. O comando `poetry check --lock`
verifica a consistência do lockfile. Em seguida, `poetry sync --only main,dev`
instala as dependências dos grupos principal e de desenvolvimento a partir de
[`poetry.lock`](../poetry.lock), sem nova resolução. Essa etapa tem acesso à rede.

A etapa de testes configura SQLite em memória, uma chave Flask fictícia e
desativa o carregamento do `.env`. O Pytest roda em um serviço transitório do
systemd, com filtro seccomp para bloquear operações de socket no processo
de teste e em seus subprocessos. Antes da suíte, o workflow exige que a
criação de sockets IPv4, IPv6 e Unix seja recusada com `EPERM` no processo
da verificação e em um subprocesso. Isso cobre as conexões de rede e por
socket Unix usadas pelo PyMySQL.

No fluxo de desenvolvimento, o resultado do job `Testes` integra a
revisão do pull request para `main`. Após o merge, o resultado do push
confirma a execução da suíte na revisão integrada. O histórico da
validação inicial está em [STATUS.md](STATUS.md#integração-contínua).

## Organização

A suíte atual contém testes nas categorias:

- auth
- core
- dashboard
- database
- dto
- integrations
- mercado
- scripts
- services
- utils

Consultar a árvore real antes de criar novos módulos.

## Padrão de desenvolvimento

O [fluxo de desenvolvimento](../AGENTS.md#fluxo-de-desenvolvimento)
define as aprovações e o momento da atualização documental.

1. Planejar a validação conforme o contrato existente e os critérios de aceite.
2. Criar ou adaptar os testes pertinentes à alteração. Após a implementação,
   executar os testes direcionados e a regressão completa quando aplicáveis.
   Comunicar qualquer impedimento à regressão completa e indicar seu impacto
   no aceite.
3. Revisar o diff para identificar riscos, regressões, alterações fora
   do escopo e testes ausentes.
4. Após correções, reexecutar as verificações afetadas e revisar
   novamente as partes alteradas.
5. Apresentar os comandos executados, os resultados, as falhas, as
   limitações e as verificações pendentes para a aprovação final.

### Alcance das evidências

- **Testes locais:** registrar o comando, a revisão avaliada e, para
  o Pytest, os totais de casos aprovados e falhas.
- **Mocks e SQLite:** indicar os contratos simulados e quais fronteiras
  transacionais foram exercitadas. Testes simulados não valem como
  evidência de validação no MySQL real.
- **Validação manual no MySQL/InnoDB:** registrar somente as verificações
  efetivamente realizadas conforme a [política do banco](DATABASE.md),
  com o ambiente e os limites da evidência.
- **CI:** associar o resultado ao evento, à execução e à revisão
  validada. Registrar a duração total do job e, quando constarem dos
  logs, a contagem e o tempo do Pytest. Indicar as verificações
  pendentes até obter o resultado da execução correspondente.

## Testes unitários

Utilizar mocks para isolar:

- Banco de dados.
- APIs externas.
- Services dependentes.
- Operações que não devem produzir efeitos reais.

Verificar:

- Retornos.
- Parâmetros.
- Chamadas.
- Exceções.
- Validações.
- Ausência de operações indevidas.

Evitar testes duplicados que verifiquem exatamente
o mesmo contrato.

## Testes de queries

Verificar quando pertinente:

- SQL parametrizado.
- Parâmetros expansíveis com `bindparam(expanding=True)`.
- Uso das colunas geradas.
- Condições de origem e app_id.
- Normalização dos identificadores.
- Tratamento de resultados vazios.
- IDs inválidos.
- Ordenação e remoção de duplicações.
- Preservação de FOR UPDATE.
- Ausência de commit e rollback nas queries.

## Testes transacionais

O wrapper das coleções usa SQLite em memória e substitui a persistência
do lote por operações de teste para verificar:

- Commit.
- Rollback.
- Independência entre lotes.
- Reutilização da Connection.
- Propagação de exceções.

Os [testes da associação do contêiner](../tests/services/test_catalogo_conteineres.py)
executam as consultas reais de variante e contêiner em um arquivo SQLite
temporário com conexões independentes. A escrita usa um upsert equivalente
do SQLite no lugar do `ON DUPLICATE KEY UPDATE` do MySQL. Os casos verificam
o vínculo correto, sua preservação na ausência de variante e a rejeição de
conflitos antes da gravação. Também verificam rollback após a persistência,
visibilidade em outra conexão somente após commit e preservação do ID sem
duplicação ao reexecutar em outra transação.

Os testes com mocks conferem a consulta parametrizada, as mensagens de erro
e a ausência de operações na conexão diante de entradas inválidas. O teste
da query do contêiner verifica o envio de `item_catalogo_id=None` e a
preservação do valor gravado pela expressão `COALESCE` no SQL emitido.
A execução desse SQL no MySQL/InnoDB permanece pendente.

Os mocks verificam, entre outros contratos, o SQL gerado, os parâmetros,
a ordem das chamadas, a persistência simulada e o tratamento de falhas.
O SQLite testa a fronteira transacional com dados de teste. Nenhum deles
reproduz integralmente os bloqueios e o isolamento do InnoDB.

### Orquestração dos contêineres

Os [testes da importação](../tests/services/test_catalogo_importacao_conteineres.py)
verificam em memória a ordenação, o limite de 100 e a rejeição do conjunto
inteiro quando o registro 101 é inválido ou repete uma identidade normalizada.
Com mocks, verificam que um DTO incompatível na última posição resulta em
zero chamadas a `begin()`, `connect()` e à persistência. A substituição de um
elemento da lista durante a abertura da transação verifica, por identidade,
que os objetos persistidos são exatamente os que passaram pela validação.

As suítes de associação e importação compartilham o engine SQLite temporário
e o upsert equivalente nas [fixtures de contêineres](../tests/services/conftest.py).
Uma leitura independente verifica a idempotência lógica na reexecução
(mesmo ID e vínculo) e, diante de conflito após uma escrita no segundo lote,
o rollback integral desse lote e a preservação dos 100 registros do primeiro.
Falhas simuladas na resposta ao commit e em `Connection.close()` verificam a
propagação do erro exposto e permitem observar a gravação já efetivada.
Continuam pendentes no MySQL/InnoDB a execução do upsert nativo, o isolamento
efetivo, os bloqueios, a concorrência e as desconexões reais.

### Orquestração integrada dos conteúdos dos contêineres

A suíte permanente de [importação](../tests/services/test_catalogo_importacao_conteineres.py)
exercita a preparação global, a unicidade das identidades após a normalização,
a rejeição de entradas inválidas inclusive na posição 101, os campos de
conteúdos ausentes, nulos, vazios ou incompatíveis, a ordenação, o limite
de 100 e a preservação da entrada original. Os
[testes dos DTOs](../tests/dto/test_conteineres_dto.py) e do
[normalizador de conteúdos](../tests/integrations/test_normalizador_conteudos_csgo_api.py)
verificam a imutabilidade das representações válidas, a normalização sem
ID interno e a preservação do contrato e da precedência de validações do
normalizador anterior.

Com mocks, verifica-se a validação integral do lote fornecido diretamente,
incluindo os DTOs internos, antes da abertura da conexão ou persistência.
A substituição e a reordenação da sequência original durante a abertura
verificam a preservação da identidade e da ordem dos objetos validados,
a reutilização da conexão e o emprego do ID interno retornado pelo serviço
do contêiner. Os [testes da query de conteúdos](../tests/database/test_conteudos_conteineres_catalogo.py)
conferem o SQL MySQL parametrizado, `LAST_INSERT_ID(id)`, a preservação dos
campos de identidade e a semântica de `COALESCE` dos metadados opcionais.

Os testes integrados executam os normalizadores, a orquestração, os serviços
de associação e persistência e as consultas reais de resolução e leitura.
As [fixtures](../tests/services/conftest.py) usam SQLite temporário em arquivo
com `NullPool` e substituem os upserts MySQL por operações equivalentes com
`ON CONFLICT` e `RETURNING id`. As chaves únicas da fixture modelam as
identidades lógicas de contêineres e conteúdos esperadas pelo upsert. A
fixture não define chaves estrangeiras nem comprova as constraints físicas
instaladas no MySQL.

As leituras em conexões independentes verificam a visibilidade após commit,
a coexistência de conteúdos comuns e raros e entre contêineres distintos,
a preservação dos vínculos e IDs na reexecução e a semântica aditiva,
incluindo a preservação e atualização de opcionais e o índice de pintura
zero. Os cenários de falha intermediária verificam o rollback conjunto de
inserções e atualizações, inclusive após a escrita de conteúdos, e a
preservação do lote anterior. A suíte também verifica a propagação de
falhas expostas de abertura, processamento, rollback, commit e liberação,
incluindo a perda simulada da resposta após uma gravação efetivada.

Na revisão independente, verificações complementares executadas fora da
suíte permanente compararam os normalizadores com o `HEAD` e simularam
dois cenários adicionais com SQLite. A falha anterior à efetivação do
commit propagou a exceção e deixou ambas as tabelas sem registros. A falha
interna simulada no reset do pool foi tratada pelo SQLAlchemy, com a
gravação confirmada e o resumo retornado corretamente. Os resultados
quantitativos da suíte e dessas verificações constam em
[STATUS.md](STATUS.md#baseline-de-testes).

Essas evidências são específicas dos mocks, do SQLite e dos cenários
simulados. A confirmação do [esquema instalado](DATABASE.md#requisitos-para-a-importação-integrada)
é requisito anterior à execução operacional, e a validação empírica do
upsert nativo no MySQL/InnoDB permanece pendente.

## Validação futura em MySQL/InnoDB

A etapa atual usa Pytest, mocks, SQLite temporário quando aplicável
e revisão estática de SQL, transações, índices e constraints.
A infraestrutura dedicada de integração MySQL está fora da prioridade
atual. Na estabilização, especialmente antes de habilitar múltiplos
escritores, reavaliar as seguintes verificações empíricas:

- Concorrência.
- Deadlocks.
- Isolamento efetivo das conexões SQLAlchemy.
- Bloqueios adquiridos por `FOR UPDATE`.
- Rollback de associações.
- Idempotência.
- Recuperação de conexão.
- Commit com resultado incerto.

Caso sejam realizados, os testes devem usar ambiente isolado e
autorização para operações que modifiquem dados.

## Testes de integrações

Os clients externos devem tratar:

- Erros de autenticação.
- Timeouts.
- Respostas inválidas.
- Limites de requisição.
- Falhas temporárias.
- Dados incompletos.

Os testes unitários de clientes usam respostas e falhas simuladas.
Os resultados dessa suíte verificam o tratamento no código e não
comprovam disponibilidade ou comportamento em tempo real dos provedores.

## Qualidade

Não alterar asserts simplesmente para esconder
um comportamento incorreto.

Se um teste falhar, investigar se o problema está
na implementação, no contrato ou no teste.

Registrar resultados reais sem inventar cobertura
percentual ou resultados de integração.