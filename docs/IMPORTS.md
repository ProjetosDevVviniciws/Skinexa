# Skinexa — Importações e Alimentação do Catálogo

## Objetivo

Documentar como dados externos são consultados,
normalizados, validados e persistidos no catálogo.

## Fonte principal do catálogo

CSGO-API.

Os clients e normalizadores existentes devem ser
reutilizados antes de criar novas integrações.

## Pipeline operacional de coleções

```text
Consultar API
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

O [script de importação relacional](../scripts/importar_colecoes_csgo_api.py)
chama `preparar_colecoes_csgo_api()` para o conjunto completo antes
de dividi-lo. A persistência reutiliza os DTOs e os conjuntos de `skin_ids`
preparados. A ordenação por `(fonte, id_externo)` determina a sequência
entre lotes e dentro de cada lote. A lista original é preservada.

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

O script usa lotes de até 100 registros, com tamanho fixo.

- Cada lote utiliza uma transação independente.
- Commits anteriores permanecem confirmados se
  um lote posterior falhar.
- Não misturar registros pertencentes a diferentes
  lotes dentro da mesma transação.

## Wrapper transacional

O script usa `importar_lote_colecoes_preparadas_csgo_api_transacional()`,
em [importacao_colecoes.py](../src/skinexa/services/catalogo/importacao_colecoes.py).
O wrapper usa `engine.begin()` uma vez por lote. Todas as operações
usam a mesma `Connection`. O wrapper chama `commit()` explicitamente
e distingue falhas nessa chamada de falhas na liberação da conexão.
O resumo retorna após o commit e a liberação bem-sucedidos.
Esse é o ponto de entrada público da persistência relacional. Os registros brutos são preparados pela camada operacional antes da chamada.

## Renovação preventiva do pool

A opção `--renovar-pool [LOTES]` fica desativada por padrão. Use
`--aplicar --renovar-pool` para renovar a cada 10 lotes confirmados ou reconciliados
ou `--aplicar --renovar-pool 5` para usar um intervalo de 5. O
intervalo deve ser um inteiro positivo. A prévia continua sem carregar
o engine mesmo quando a opção está presente.

A renovação usa `engine.dispose()` após um lote confirmado por
`COMMIT` ou reconciliado e somente quando ainda há lotes a processar. Se a
renovação falhar, a execução termina com código 1 e mantém o resumo
dos lotes confirmados e reconciliados. Um lote rejeitado ou não
reconciliado não conta para o intervalo nem dispara uma renovação.

O engine conserva `pool_pre_ping=True` e `pool_recycle=280`.
A renovação é manutenção opcional entre lotes. Seu efeito sobre
conexões instáveis não foi validado em MySQL.

## Recuperação de conexão

A Tarefa 008B permite até três tentativas totais por lote, incluindo a
inicial. O retry é restrito à abertura do contexto transacional,
antes de o wrapper entregar uma conexão ao processamento. Exige um
`DBAPIError` com `OperationalError` do PyMySQL e código inteiro
`2006` ou `2013` no primeiro argumento da exceção original.

Cada tentativa usa um novo contexto transacional e o mesmo lote
preparado. Quando `connection_invalidated` for verdadeiro, o
SQLAlchemy já invalidou a conexão e o próximo checkout é suficiente.
Se o código de desconexão for reconhecido na abertura sem esse sinal,
o script chama `engine.dispose()` antes de tentar novamente. Falha
no descarte ou esgotamento das tentativas interrompe a importação.

Falhas no processamento ou sem fase identificada encerram a
importação sem retry. A validação em SQLite
verifica rollback no processamento, mas não estabelece a política de
retry dessa fase em MySQL. Erros de negócio, programação e integridade,
deadlocks (`1213`) e lock wait timeouts (`1205`) ficam fora desta
política automática.

Esta política é independente da renovação preventiva do pool e
dos fluxos do [catálogo comercial](../scripts/importar_catalogo_csgo_api.py)
e do [preenchimento legado](../scripts/preencher_colecoes_csgo_api.py).

## Reconciliação de COMMIT incerto

A Tarefa 008C permite uma conferência automática após desconexão
PyMySQL 2006 ou 2013 originada na chamada a `commit()`, quando o estado
esperado foi capturado e a conexão de escrita foi liberada com sucesso.
Se o SQLAlchemy não invalidou a conexão, o CLI descarta o pool antes
da leitura. A conferência usa outra conexão física no mesmo destino
e uma transação de leitura sob `REPEATABLE READ`.

O CLI compara os metadados das coleções, as variantes comerciais e
seus vínculos, inclusive a fonte preservada do vínculo. Vínculos de
outras skins podem permanecer pelo contrato aditivo. Vínculos com
coleção incompatível para uma skin do lote impedem a reconciliação.
Quando o estado coincide, o lote é contabilizado uma vez como
reconciliado e a execução continua. A coincidência comprova o estado
observado, e o resultado do `COMMIT` original pode continuar
desconhecido.

Divergência, evidência incompleta ou falha de liberação, descarte do
pool ou leitura interrompem o fluxo sem repetir a gravação. O erro
1213 originado na chamada a `commit()` é contabilizado exclusivamente
como rejeição, inclusive se também houver falha de liberação. Se o
`COMMIT` retornou com sucesso e só a liberação falhou, o lote é
contabilizado como confirmado por `COMMIT` e a execução é interrompida.

A reconciliação pressupõe um único escritor sobre itens, coleções e
vínculos. Mocks e SQLite isolado exercitaram o fluxo. Desconexões reais,
isolamento efetivo, concorrência e comportamento do pool no
MySQL/InnoDB permanecem pendentes.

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

Na raiz do repositório, execute a prévia:

```bash
poetry run python -m scripts.importar_colecoes_csgo_api
```

A prévia consulta a categoria `collections` da CSGO-API e valida o
conjunto completo sem carregar o engine de escrita nem acessar o banco.
Ela mostra coleções validadas, `skin_ids` distintos, lotes previstos
e o aviso de coleções sem skins, quando houver. Lista vazia termina sem
transação ou confirmação. Os totais da prévia descrevem os dados da API.

Para aplicar manualmente:

```bash
poetry run python -m scripts.importar_colecoes_csgo_api --aplicar
```

A opção exige um terminal interativo. O script mostra banco, host,
porta e quantidade de coleções, sem imprimir usuário, senha ou URL.
Confira o destino exibido e digite exatamente `APLICAR`. Em caso de
destino ambíguo, resposta diferente, fim de entrada ou cancelamento,
a gravação é interrompida antes de abrir uma transação. O destino
aceito é uma configuração TCP identificável de `mysql+pymysql`.
Use `--help` para consultar as opções.

Planejar a primeira execução em sequência, com um único escritor do
fluxo relacional, sem sobreposição com rotinas que alterem itens,
coleções ou vínculos. A ordem do script não coordena sessões externas.
Essa restrição operacional deve ser revista antes de habilitar
múltiplos escritores.

## Relatórios

O serviço de lote já retorna `colecoes_processadas`,
`relacionamentos_processados` e `skin_ids_sem_correspondencia`.
Relacionamentos processados incluem vínculos já existentes.

O relatório separa lotes confirmados por `COMMIT`, reconciliados,
rejeitados no `COMMIT`, não reconciliados, com falha fora da
reconciliação e não tentados. Os três contadores de negócio incluem
apenas lotes confirmados por `COMMIT` ou reconciliados. Em caso de
erro, o CLI identifica o lote sem expor a exceção original.
Se o fluxo interromper, o código de saída é 1 e o relatório preserva
os resultados anteriores. Se o resultado do `COMMIT` continuar
incerto ou a fase for desconhecida, reconcilie manualmente antes de
tentar de novo.

## Associação do contêiner ao seu item comercial

O [serviço de associação](../src/skinexa/services/catalogo/conteineres.py)
`persistir_conteiner_csgo_api_com_item_catalogo()` recebe um único
`ConteinerCatalogoDTO` já normalizado, com `fonte="csgo_api"` e
`item_catalogo_id` ausente. A consulta parametrizada busca a variante pelo par
`(fonte, id_externo)`. O item encontrado deve ser uma caixa do CS2
(`app_id=730`, `tipo_item="caixa"`). O serviço reutiliza o upsert existente
e retorna o ID interno do contêiner.

Quando a variante está ausente, a gravação recebe `item_catalogo_id=None`.
Um novo contêiner fica sem vínculo. Em um registro existente, o `COALESCE`
do upsert conserva o ID já gravado. Quando há uma variante válida, um vínculo
existente com outro item é rejeitado antes da gravação. A operação também
rejeita identidades de variante duplicadas, variantes órfãs e itens de outro
jogo ou tipo.

As leituras e a gravação usam a mesma `Connection`. O chamador controla o
commit ou o rollback e deve garantir **um único escritor** para o fluxo.
A verificação do vínculo existente e o upsert são operações separadas.
A execução do upsert no MySQL/InnoDB segue pendente de validação empírica.
O alcance da cobertura automatizada está na
[estratégia de testes](TESTING.md#testes-transacionais).

## Orquestração dos contêineres da CSGO-API

No [serviço de importação](../src/skinexa/services/catalogo/importacao_conteineres.py),
`preparar_lotes_conteineres_csgo_api()` recebe a lista completa de registros
da categoria `caixas`. Em memória, normaliza cada registro e verifica a
unicidade do par `(fonte, id_externo)` após a normalização. Um erro no último
registro, inclusive uma identidade repetida, impede a entrega do primeiro
lote. Após validar todo o conjunto, o serviço ordena os DTOs por esse par e
devolve uma lista de tuplas de até 100 contêineres. A lista vazia gera zero lotes.

`importar_lote_conteineres_preparados_csgo_api_transacional()` recebe um lote
proveniente dessa preparação global. Antes de abrir a transação, materializa
os DTOs em uma tupla, verifica o limite de 100 e os tipos dos elementos e
usa a mesma validação do serviço de associação para exigir em cada DTO a
fonte `csgo_api` e `item_catalogo_id` igual a `None`. Um DTO incompatível
impede a abertura da conexão e a persistência de qualquer registro do lote.
Um lote vazio retorna `{"conteineres_processados": 0}` sem acessar o banco.

Com **um único escritor**, cada lote não vazio usa uma transação independente
e uma única conexão. O serviço entrega os mesmos DTOs validados, em ordem,
a `persistir_conteiner_csgo_api_com_item_catalogo()`. A resolução da variante
e a verificação do vínculo existente ocorrem nessa transação. Uma falha de
processamento aciona o rollback do lote, preservando os lotes já confirmados.
A reexecução com o mesmo ID interno e a preservação do vínculo comercial
foram verificadas com um upsert equivalente em SQLite. [Testes da orquestração](TESTING.md#orquestração-dos-contêineres)

O resumo `conteineres_processados` inclui registros reencontrados e só é
devolvido após o contexto transacional encerrar sem expor exceção. O serviço
propaga as exceções expostas por esse contexto. O pool do SQLAlchemy pode
tratar falhas internas no reset da conexão sem propagá-las ao serviço.
Uma falha de liberação pode ocorrer após uma gravação confirmada, e a perda
da resposta ao commit pode deixar o resultado incerto. A importação de
contêineres não faz retry automático nem reconciliação de `COMMIT`.

## Orquestração integrada dos conteúdos dos contêineres

O [serviço de importação](../src/skinexa/services/catalogo/importacao_conteineres.py)
`preparar_lotes_conteineres_com_conteudos_csgo_api()` recebe a lista completa
de registros da categoria `caixas`. Os [DTOs preparados](../src/skinexa/dto/catalogo/conteineres.py)
`ConteudoConteinerPreparadoDTO` e `ConteinerComConteudosPreparadoDTO` usam
`frozen=True` e `slots=True`. Cada agrupamento reúne o DTO do contêiner e
uma tupla de conteúdos normalizados independentemente do seu ID interno.
As estruturas internas dos DTOs válidos são imutáveis.

A preparação normaliza e valida globalmente os contêineres e conteúdos em
memória, preservando a entrada original. Verifica a unicidade de cada
contêiner por `(fonte, id_externo)` e, dentro dele, de cada conteúdo por
`(fonte, id_externo_conteudo, tipo_conteudo)`, após a normalização.
Os campos `contains` e `contains_rare` ausentes, nulos ou com listas vazias
representam ausência de novos conteúdos. Outros tipos de valor para esses
campos são rejeitados, assim como registros de conteúdo inválidos.
Qualquer erro no conjunto, inclusive no registro 101, impede a entrega
do primeiro lote. Os contêineres são ordenados pela identidade externa e
seus conteúdos pela identidade dentro do contêiner. O retorno é uma lista
de tuplas de até 100 agrupamentos. A lista vazia gera zero lotes.

`importar_lote_conteineres_com_conteudos_preparados_csgo_api_transacional()`
recebe um lote da preparação global. Antes de `engine.begin()`, materializa
a sequência em uma tupla e valida o limite efetivo, os tipos dos grupos e
dos DTOs internos, a estrutura em tupla dos conteúdos, todos os campos
normalizados, a fonte `csgo_api`, a ausência de vínculo comercial informado
no contêiner e a unicidade das identidades no lote. Entradas incompatíveis
impedem a abertura da conexão e qualquer persistência. A execução preserva
a identidade e a ordem dos objetos materializados e validados, inclusive
se a sequência original mudar durante a abertura da transação.

Sob a premissa de **um único escritor**, cada lote não vazio usa uma única
conexão e uma transação independente. A resolução da variante e as demais
verificações dependentes do banco ocorrem dentro da transação. A orquestração
reutiliza `persistir_conteiner_csgo_api_com_item_catalogo()` e
`persistir_conteudo_conteiner_catalogo()`. Com o ID interno positivo
efetivamente retornado pela persistência do contêiner, constrói o DTO de
persistência de cada conteúdo correspondente. Os contratos públicos
anteriormente aprovados de normalização e importação exclusiva de
contêineres foram preservados.

A identidade lógica persistida do conteúdo é
`(conteiner_catalogo_id, fonte, id_externo_conteudo, tipo_conteudo)`.
O mesmo identificador externo pode coexistir em `contains` e `contains_rare`
e em contêineres distintos. A importação é aditiva, preservando os conteúdos
e vínculos anteriormente cadastrados quando ausentes na nova entrada.
O upsert existente atualiza os dados fornecidos, conserva os IDs internos
e preserva metadados opcionais existentes quando o novo valor é `None`,
conforme a semântica de `COALESCE`. O índice de pintura zero é um valor
válido e pode substituir o valor anterior. A idempotência lógica foi
verificada com a persistência equivalente em SQLite.

Contêineres e conteúdos compartilham a fronteira transacional do lote.
Uma falha de processamento aciona o rollback conjunto de inserções e
atualizações, preservando os lotes anteriormente confirmados. O resumo
contém `conteineres_processados` e `conteudos_processados`, incluindo
registros reencontrados, e só retorna após o encerramento do contexto
transacional sem exceção exposta. Um lote vazio retorna zero para ambas
as métricas sem acessar o banco. As exceções expostas durante a abertura,
o processamento, o rollback, o commit ou a liberação são propagadas.
Falhas internas tratadas pelo pool do SQLAlchemy podem ficar invisíveis
ao serviço. Uma falha de liberação pode ocorrer após o commit e a perda
da resposta ao commit pode deixar o resultado incerto.

O serviço integrado não realiza retry automático, renovação do pool nem
reconciliação automática de `COMMIT`. A cobertura e os limites da evidência
estão em [TESTING.md](TESTING.md#orquestração-integrada-dos-conteúdos-dos-contêineres).
A futura execução operacional depende da confirmação do
[esquema instalado no MySQL](DATABASE.md#requisitos-para-a-importação-integrada).

## Pendências

- [x] Prévia, confirmação explícita, lotes de 100 e relatório consolidado.
- [x] Testes do script com mocks para sucesso, recusa e falha transacional.
- [x] Renovação preventiva opcional do pool entre lotes confirmados (Tarefa 008A).
- [x] Recuperação na abertura, com até três tentativas totais por lote (Tarefa 008B).
- [x] Reconciliação de `COMMIT` incerto com testes automatizados (Tarefa 008C).
- [ ] Avaliar retry após falha durante o processamento no MySQL, deadlocks e timeouts de bloqueio.
- [ ] Validação de concorrência, rollback e repetição de lotes no InnoDB.
- [x] Orquestração integrada dos conteúdos dos contêineres.
- [ ] Planejar os scripts operacionais dos demais agrupamentos (6.3.3.8).
- [ ] Confirmar o esquema instalado antes da futura execução operacional da importação integrada.