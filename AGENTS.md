# AGENTS.md — Skinexa 1.0

## Objetivo

O Skinexa é uma plataforma web para acompanhamento, pesquisa,
análise histórica e comparação de preços de itens do Counter-Strike 2.

O desenvolvimento deve seguir o roadmap técnico documentado em
`docs/ROADMAP.md`, respeitando o estado atual em `docs/STATUS.md`.

## Stack

- Python 3.12
- Flask com Application Factory
- SQLAlchemy Core
- MySQL 8 com InnoDB
- Poetry
- Pytest
- HTML, CSS, JavaScript e Bootstrap 5.3
- Integrações com CSGO-API, Skinport, CSFloat,
  Steam OpenID e BCB/PTAX

Verificar sempre o `pyproject.toml` antes de assumir
versões, dependências ou ferramentas disponíveis.

## Arquitetura

Respeitar as camadas existentes:

- `routes`: endpoints e interação HTTP
- `services`: regras de negócio e orquestração
- `database/queries`: consultas e persistência SQL
- `integrations`: comunicação com serviços externos
- `dto`: contratos e transporte de dados
- `domain`: conceitos e regras de domínio
- `utils`: funções auxiliares reutilizáveis
- `scripts`: execução operacional e importações

Inspecionar a organização real do repositório antes
de criar ou mover arquivos.

Não introduzir ORM declarativo nem novos frameworks
sem necessidade explicitamente aprovada.

## Regras de implementação

1. Trabalhar somente na tarefa solicitada.
2. Inspecionar os arquivos envolvidos antes de modificá-los.
3. Preservar assinaturas públicas e contratos existentes,
   salvo quando a tarefa exigir sua alteração.
4. Preferir modificações pequenas e incrementais.
5. Evitar duplicação de lógica.
6. Preservar a nomenclatura predominante em português.
7. Utilizar SQL parametrizado com SQLAlchemy Core.
8. Não adicionar dependências sem justificar.
9. Não modificar código não relacionado à tarefa.
10. Não remover funcionalidades existentes sem autorização.
11. Não marcar etapas do roadmap como concluídas sem evidência.
12. Não inventar arquivos, tabelas, colunas ou endpoints.
13. Consultar o código real em caso de divergência com a documentação.

## Fluxo de desenvolvimento

1. Consultar [ROADMAP.md](docs/ROADMAP.md), [STATUS.md](docs/STATUS.md),
   este arquivo, a documentação técnica e as skills pertinentes, quando disponíveis.
2. Analisar a tarefa e apresentar um plano com objetivo, escopo, arquivos
   envolvidos, riscos, dependências, testes, critérios de aceite e
   documentação afetada.
3. Aguardar a aprovação explícita do plano pelo desenvolvedor antes de implementar.
4. Implementar exclusivamente o escopo aprovado.
5. Executar as validações previstas em [TESTING.md](docs/TESTING.md),
   incluindo testes direcionados e regressão completa conforme o plano,
   e verificar os critérios de aceite.
6. Revisar o diff e identificar riscos, regressões, alterações fora do
   escopo e testes ausentes.
7. Apresentar as alterações, as evidências de validação, as limitações
   e as pendências.
8. Aguardar a aprovação final explícita do desenvolvedor.
9. Após a aprovação final, atualizar os documentos autorizados e
   registrar somente informações comprovadas.
10. Apresentar o diff final ao desenvolvedor. O commit e o push cabem
    exclusivamente ao desenvolvedor.
11. Não iniciar automaticamente a próxima tarefa.

Nos pull requests para `main`, usar o resultado do job `Testes` do GitHub
Actions como evidência na revisão antes do merge. Após o merge, conferir a
execução disparada pelo push para `main`. Registrar os resultados conforme
a [estratégia de testes](docs/TESTING.md#integração-contínua).

Alterações materiais de escopo exigem nova aprovação explícita do plano
antes da implementação. Mudanças no código após a revisão exigem nova
validação e revisão das partes afetadas. A aprovação final se refere
à versão revisada e validada.

### Estratégia de branches

- Criar uma branch por etapa ou tópico funcional numerado do roadmap que
  reúna subtópicos relacionados em uma entrega técnica coesa. Delimitar a
  entrega pelo resultado técnico esperado. Usar o nível do título e a
  profundidade da numeração para localizar os itens no roadmap.
- Quando houver ambiguidade na delimitação do tópico funcional, apresentar
  o escopo proposto da branch para aprovação do desenvolvedor antes de
  criá-la.
- Desenvolver os subtópicos do mesmo tópico funcional na mesma branch.
  A etapa 6.3.3.7, Agrupamentos adicionais e contêineres, reúne na branch
  `feat/agrupamentos-adicionais-conteineres` a associação do contêiner ao item
  comercial, a orquestração dos contêineres e a orquestração dos conteúdos.
- Aplicar individualmente a cada subtópico o planejamento, a aprovação
  explícita do plano, a implementação, os testes, o Code Review independente,
  a aprovação final, a atualização documental autorizada e os commits.
- Realizar o Pull Request para `main` e o merge após a conclusão e validação
  do tópico funcional. Permitir entregas parciais com justificativa técnica,
  validação do escopo entregue e aprovação explícita do desenvolvedor.
- Após o merge de uma entrega parcial, permitir a reutilização da branch do
  tópico quando ela estiver sincronizada com `main` e o próximo Pull Request
  contiver somente as alterações da nova entrega.
- O desenvolvedor realiza os commits, os pushes, a abertura dos Pull Requests
  e os merges. Usar uma modalidade de merge que preserve os commits
  individuais e a rastreabilidade das alterações.
- Aplicar as verificações de CI deste fluxo ao Pull Request para `main` antes
  do merge e ao push resultante para `main`, inclusive em entregas parciais.

### Nomenclatura de branches

| Tipo de alteração | Prefixo | Exemplo |
|---|---|---|
| Nova funcionalidade | `feat/` | `feat/agrupamentos-adicionais-conteineres` |
| Correção de problema | `fix/` | `fix/importacao-catalogo` |
| Refatoração | `refactor/` | `refactor/consultas-catalogo` |
| Documentação | `docs/` | `docs/estrategia-branches` |
| Infraestrutura de CI | `ci/` | `ci/github-actions` |
| Melhoria de testes | `test/` | `test/importacao-relacional` |

- Utilizar nomes descritivos e objetivos, em português, com letras
  minúsculas, sem acentos e com palavras separadas por hífen.
- Nomear a branch conforme a natureza predominante da entrega.
- Manter correções, refatorações, testes e atualizações documentais
  relacionados ao tópico em desenvolvimento na branch desse tópico.
  Resolver os achados do Code Review na branch da implementação atual.
- Utilizar branches específicas com os prefixos `fix/`, `refactor/`, `docs/`,
  `ci/` e `test/` para alterações independentes do tópico em desenvolvimento.
- Aplicar a nomenclatura às novas branches e preservar os nomes das branches
  existentes.

## Banco de dados — regra obrigatória

O desenvolvedor gerencia o MySQL pelo MySQL Workbench e executa pessoalmente
os comandos no banco real. A política está em [DATABASE.md](docs/DATABASE.md).

O Codex NÃO deve:

- Conectar-se ao MySQL real ou executar comandos nesse banco;
- Executar CREATE, ALTER, DROP, TRUNCATE ou DELETE no MySQL real;
- Executar scripts de importação que gravem dados reais;
- Criar arquivos de migração incremental ou aplicar migrações automaticamente;
- Reinicializar ou popular tabelas reais;
- Executar operações destrutivas ou persistentes sem autorização.

Pode:

- Inspecionar arquivos SQL versionados;
- Preparar scripts SQL para revisão;
- Criar testes com mocks;
- Utilizar bancos temporários de teste isolados,
  quando a tarefa permitir;
- Explicar o propósito, os riscos e a validação de uma mudança de esquema.

Para qualquer mudança de esquema, apresentar o SQL ao usuário
e aguardar que ele execute manualmente.

## Importações

- Usar transações independentes por lote.
- Manter o tamanho padrão planejado de 100 registros.
- Não colocar commits ou rollbacks dentro das queries.
- O tratamento de reconexão pertence à camada operacional.
- A recuperação de conexão deve tratar somente falhas previstas.
- Considerar idempotência e transações com resultado incerto.
- Validar conflitos globais antes de dividir dados em lotes.
- Não misturar consulta externa, normalização e persistência
  em uma única função de responsabilidade genérica.

Consulte [IMPORTS.md](docs/IMPORTS.md) para os contratos operacionais,
incluindo a política de recuperação e o tratamento de `COMMIT`
incerto. As pendências da etapa atual estão em [STATUS.md](docs/STATUS.md).

## Testes

Consultar [TESTING.md](docs/TESTING.md) para planejar a validação,
atualizar ou criar os testes pertinentes e registrar os resultados.
O baseline vigente e o histórico das regressões ficam em
[STATUS.md](docs/STATUS.md).

Só declare uma funcionalidade concluída ou um teste executado com
evidência. Afirmações de segurança, integridade, idempotência ou
desempenho devem indicar o alcance da evidência disponível.

## Sincronização da documentação

Avaliar o impacto na documentação durante o planejamento e revisar
essa análise após a implementação, inclusive em mudanças pontuais.
Consultar os documentos relacionados, incluindo `README.md`,
`AGENTS.md`, `ROADMAP.md` e `STATUS.md` quando pertinentes.

Após a aprovação final, atualizar somente os documentos autorizados
e diretamente afetados. Registrar progresso, evidências e pendências
em [STATUS.md](docs/STATUS.md). Atualizar o progresso em
[ROADMAP.md](docs/ROADMAP.md) somente quando houver conclusão efetiva
do item correspondente.

Não registrar funcionalidades como concluídas sem implementação e
validação correspondentes. Falhas e validações obrigatórias pendentes
impedem o registro de conclusão.

Não alterar documentação apenas por padronização, reformatação
ou preferência de estilo, salvo quando solicitado.

Ao concluir a tarefa, informar quais documentos foram atualizados
ou declarar que nenhuma atualização documental foi necessária.

## Documentação de funções e testes

Todas as funções de teste devem possuir uma docstring
em português, seguindo o padrão já utilizado no projeto.

### Regras obrigatórias

1. Ao criar uma nova função de teste, adicionar uma docstring
   imediatamente abaixo da declaração da função.

2. A docstring deve explicar brevemente o comportamento,
   cenário ou regra que o teste verifica.

3. Ao modificar uma função de teste existente, verificar
   se sua docstring continua representando corretamente
   o comportamento testado.

4. Se a finalidade ou o comportamento verificado pelo teste
   mudar, atualizar também a docstring.

5. Preservar as docstrings existentes quando continuarem
   corretas, evitando alterações desnecessárias.

6. Utilizar linguagem objetiva, clara e em português,
   mantendo a consistência com os demais testes.

7. Preferir docstrings curtas, de uma a três linhas.
   Utilizar descrições maiores somente quando necessário.

8. Não adicionar comentários redundantes que apenas
   repitam o nome da função sem explicar o comportamento.

### Exemplo de teste simples

```python
def test_bloquear_itens_conjunto_vazio():
    """Não executa SQL quando o conjunto está vazio."""
```

### Exemplo de teste com validação

```python
def test_bloquear_itens_rejeita_skin_id_invalido():
    """Rejeita identificadores inválidos ou vazios."""
```

### Exemplo de teste mais elaborado

```python
def test_obter_colecoes_utiliza_colunas_geradas():
    """
    Verifica o uso das colunas geradas indexadas
    na consulta de relacionamentos das coleções.
    """
```

### Aplicação

Essas regras se aplicam a todos os arquivos de teste
do projeto, incluindo os diretórios:

- tests/auth
- tests/core
- tests/dashboard
- tests/database
- tests/dto
- tests/integrations
- tests/mercado
- tests/scripts
- tests/services
- tests/utils

Toda função de teste nova ou modificada deve ter
sua docstring revisada antes da conclusão da tarefa.

## Escopo do produto

O Skinexa 1.0 é uma plataforma de pesquisa,
acompanhamento, análise histórica e comparação
de preços de itens do Counter-Strike 2.

O Steam OpenID permanece como mecanismo de autenticação.

O Steam Community Market está previsto como
uma das fontes de preços.

### Funcionalidades fora do escopo

O Skinexa 1.0 NÃO terá:

- Inventário pessoal.
- Sincronização do Steam Inventory.
- Estimativa do valor do inventário.
- Acompanhamento de itens pertencentes à conta Steam.

Não reintroduzir essas funcionalidades sem uma
decisão explícita de alteração do roadmap.

## Segurança

- Nunca expor credenciais ou secrets.
- Nunca registrar tokens em logs.
- Respeitar autorização e autenticação existentes.
- Não utilizar dados reais sensíveis em testes.
- Preservar transações e constraints.
- Não desabilitar verificações para fazer testes passarem.

## Documentação

Consultar:

- `docs/ROADMAP.md`: planejamento completo;
- `docs/STATUS.md`: progresso atual;
- `docs/ARCHITECTURE.md`: responsabilidades;
- `docs/DATABASE.md`: regras do banco;
- `docs/IMPORTS.md`: política de importações;
- `docs/TESTING.md`: padrões de testes;
- `docs/DECISIONS.md`: decisões arquiteturais.

## Formato esperado ao concluir uma tarefa

Apresentar:

1. Resumo do que foi implementado;
2. Arquivos criados, modificados ou removidos;
3. Testes executados e resultados;
4. Riscos ou limitações identificadas;
5. Pendências que permaneceram;
6. Próximo passo recomendado.