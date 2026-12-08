# Skinexa — Importações e Alimentação do Catálogo

## Objetivo

Documentar como dados externos são consultados,
normalizados, validados e persistidos no catálogo.

## Fonte principal do catálogo

CSGO-API.

Os clients e normalizadores existentes devem ser
reutilizados antes de criar novas integrações.

## Pipeline operacional planejado para coleções

```text
Consultar API
    |
    v
Selecionar registros
    |
    v
Normalizar
    |
    v
Validar conjunto completo
    |
    v
Exibir prévia
    |
    v
Exigir confirmação para gravar
    |
    v
Dividir em lotes
    |
    v
Transação por lote
    |
    v
Relatório consolidado
```

## Normalização

- Interpretar registros da API.
- Produzir estruturas internas válidas.
- Identificar registros rejeitados.
- Não gravar dados diretamente no banco.
- Preservar regras de identidade e categoria.

## Validação global de coleções

Em [`validacao_colecoes.py`](../src/skinexa/services/catalogo/validacao_colecoes.py),
`validar_colecoes_csgo_api()` valida a lista que recebe em memória.
Ela verifica a estrutura, identidades duplicadas por `(fonte, id_externo)`
e conflitos de `skin_id` entre coleções.

O futuro script deve chamar esse validador sobre o conjunto completo
antes de dividi-lo. O serviço atual valida o lote recebido antes de
qualquer gravação. `preparar_colecoes_csgo_api()` normaliza cada registro
uma vez no lote. A persistência reutiliza o DTO e o conjunto de `skin_ids`
preparados, em ordem de `(fonte, id_externo)`, e a lista original é preservada.

## Associação de coleções

Uma skin-base pode ter várias variantes comerciais.

O serviço usa os IDs das variantes retornados por
`resolver_itens_catalogo_por_skin_ids_com_bloqueio()` com
`SELECT ... FOR UPDATE`. O mapa bloqueado vai diretamente para a
associação. A consulta dos vínculos existentes mantém o `JOIN ... FOR UPDATE`
e o serviço rejeita coleções conflitantes antes de gravar os vínculos.
Quando uma exceção sai do processamento, o wrapper transacional
aciona o rollback. O resultado de um `COMMIT` com resposta perdida
pode exigir reconciliação em uma nova conexão.

## Lotes

Estratégia planejada para o script de coleções:

- Tamanho padrão: 100 registros por lote.
- Cada lote utiliza uma transação independente.
- Commits anteriores permanecem confirmados se
  um lote posterior falhar.
- Não misturar registros pertencentes a diferentes
  lotes dentro da mesma transação.

## Wrapper transacional

`importar_lote_colecoes_csgo_api_transacional()`, em
[`importacao_colecoes.py`](../src/skinexa/services/catalogo/importacao_colecoes.py),
já abre uma transação por chamada com `engine.begin()`. Todas as
operações do lote usam a mesma `Connection` até o commit ou rollback.
A consulta HTTP, a divisão em lotes e as novas tentativas pertencem
à camada operacional.

## Recuperação de conexão

Requisito do futuro script de importação:

- Até três tentativas por lote.
- Identificar erros de conexão recuperáveis.
- Descartar o pool com engine.dispose() quando apropriado.
- Obter nova conexão na tentativa seguinte.
- Não repetir indefinidamente.
- Não tratar qualquer erro SQL como perda de conexão.

O [importador do catálogo comercial](../scripts/importar_catalogo_csgo_api.py)
implementa tratamento para falhas de conexão nessa importação. O
[preenchimento legado](../scripts/preencher_colecoes_csgo_api.py)
atualiza apenas a coluna `itens_catalogo.colecao`. O fluxo relacional de
coleções ainda precisa de uma política de novas tentativas e de
reconciliação do estado após um `COMMIT` de resultado incerto.

## Idempotência

A chave única de coleções e a chave primária do vínculo sustentam
a repetição da mesma entrada no fluxo existente. O upsert recupera o
ID da coleção e pode atualizar seus metadados. Ao reencontrar o mesmo
par item–coleção, a query preserva a fonte do vínculo.

A importação é aditiva. Vínculos ausentes da entrada atual permanecem
no banco, e a mudança para uma coleção incompatível é tratada como
conflito. Os testes com mocks verificam o tratamento de um vínculo
existente e o SQL emitido. A repetição em MySQL após falhas próximas
ao `COMMIT` permanece sem validação empírica.

## Controles de execução

Os scripts que gravam no MySQL devem exigir confirmação
explícita do usuário.

A execução padrão deve permitir validação e prévia
sem persistir dados.

Não disparar importações reais automaticamente.

Planejar a primeira execução em sequência, com um único escritor do
fluxo relacional, sem sobreposição com rotinas que alterem itens,
coleções ou vínculos. A ordem do script não coordena sessões externas.
Essa restrição operacional deve ser revista antes de habilitar
múltiplos escritores.

## Relatórios

O serviço de lote já retorna `colecoes_processadas`,
`relacionamentos_processados` e `skin_ids_sem_correspondencia`.
Relacionamentos processados incluem vínculos já existentes.

O relatório operacional ainda deve consolidar a quantidade de lotes,
os lotes confirmados, os erros e o estado final da importação.

## Pendências

- [ ] Script completo de importação das coleções.
- [ ] Prévia operacional.
- [ ] Confirmação explícita.
- [ ] Lotes de 100.
- [ ] Até três tentativas de recuperação.
- [ ] Relatório final.
- [ ] Testes do script com mocks para sucesso, falhas e repetição lógica de lotes.
- [ ] Orquestração de contêineres e conteúdos.