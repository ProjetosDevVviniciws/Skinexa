# Skinexa — Estratégia de Testes

## Ferramenta

Pytest, executado pelo Poetry.

## Baseline

O baseline vigente e o histórico das regressões estão em
[STATUS.md](STATUS.md#baseline-de-testes). A quantidade de casos
aprovados é registrada após uma execução completa e bem-sucedida.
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

Para cada tarefa:

1. Compreender o contrato existente.
2. Implementar a menor mudança necessária.
3. Criar ou adaptar testes correspondentes.
4. Executar os testes específicos.
5. Executar a regressão completa.
6. Informar resultados.
7. Atualizar [STATUS.md](STATUS.md) quando validado.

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

Os mocks verificam, entre outros contratos, o SQL gerado, os parâmetros,
a ordem das chamadas, a persistência simulada e o tratamento de falhas.
O SQLite testa a fronteira transacional com dados de teste. Nenhum deles
reproduz integralmente os bloqueios e o isolamento do InnoDB.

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