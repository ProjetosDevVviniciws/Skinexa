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

O importador relacional permite até três tentativas totais por lote
para desconexões reconhecidas na abertura da transação. Falhas durante
o processamento, encerramento ou em fase desconhecida interrompem a
importação. A reconciliação de COMMIT incerto permanece pendente.

## Testes

O último baseline confirmado é:

825 testes aprovados com `poetry run pytest`.

Esse resultado corresponde à regressão da Tarefa 008B.

O baseline deve ser atualizado após cada nova
execução completa e bem-sucedida da suíte.

O histórico de execuções anteriores permanece em [STATUS.md](docs/STATUS.md).

A etapa 6.3.3 prioriza Pytest, mocks, SQLite temporário quando aplicável
e revisão estática de SQL e transações. Infraestrutura dedicada de
integração MySQL e criação de outro banco ficam fora dos requisitos
desta etapa. Consulte [TESTING.md](docs/TESTING.md).

Para cada alteração:

1. Atualizar ou criar os testes pertinentes.
2. Executar os testes específicos.
3. Executar a suíte completa quando possível.
4. Informar quantidade de testes aprovados e falhas.
5. Distinguir testes executados, testes planejados e comportamentos não verificados.
6. Informar riscos e limitações, inclusive os de mocks e SQLite.

Só declare uma funcionalidade concluída ou um teste executado com
evidência. Afirmações de segurança, integridade, idempotência ou
desempenho devem indicar o alcance da evidência disponível.

## Atualização automática do progresso

Ao concluir cada tarefa de desenvolvimento:

1. Executar os testes relacionados à alteração.
2. Executar a suíte completa quando possível.
3. Verificar se os critérios de aceitação foram atendidos.
4. Atualizar `docs/STATUS.md` automaticamente após
   a validação bem-sucedida.
5. Registrar a tarefa concluída e suas alterações principais.
6. Atualizar o baseline com o resultado real do Pytest.
7. Preservar o histórico das execuções anteriores.
8. Atualizar a próxima tarefa e as pendências técnicas.
9. Atualizar `docs/ROADMAP.md` somente quando uma
   etapa correspondente estiver efetivamente concluída.
10. Não marcar tarefas como concluídas se houver falhas
    ou validações obrigatórias pendentes.

Caso a tarefa não seja concluída, registrar seu estado
como pendente ou bloqueado, sem substituir o último
baseline aprovado.

## Sincronização da documentação

Após qualquer alteração em arquivos do projeto, inclusive mudanças
pontuais fora de uma tarefa formal, verificar se a alteração afeta
a documentação Markdown existente, dentro ou fora de `docs/`.

Consultar os documentos relacionados, incluindo `README.md`,
`AGENTS.md`, `ROADMAP.md` e `STATUS.md` quando pertinentes.

Atualizar somente os documentos diretamente afetados, preservando
o escopo da tarefa e evitando modificações desnecessárias.

Não registrar funcionalidades como concluídas sem implementação
e validação correspondentes.

Não alterar documentação apenas por padronização, reformatação
ou preferência de estilo, salvo quando solicitado.

Ao concluir a tarefa, informar quais documentos foram atualizados
ou declarar que nenhuma atualização documental foi necessária.

O Codex não deve iniciar a próxima tarefa automaticamente.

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

Não iniciar automaticamente a próxima tarefa.