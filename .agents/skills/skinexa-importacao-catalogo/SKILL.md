---
name: skinexa-importacao-catalogo
description: Planeje ou implemente alterações na importação, no enriquecimento e nos relacionamentos do catálogo comercial do Skinexa, incluindo normalização, coleções, contêineres e conteúdos.
---

# Trabalhar na importação do catálogo do Skinexa

Use os caminhos a seguir a partir da raiz do repositório. Consulte `AGENTS.md`, `docs/ROADMAP.md` e `docs/STATUS.md` antes de delimitar a tarefa. Use `docs/IMPORTS.md` para os contratos operacionais, `docs/ARCHITECTURE.md` e `docs/DECISIONS.md` para as fronteiras de responsabilidade e decisões vigentes, e `docs/DATABASE.md` e `docs/TESTING.md` para persistência e validação.

1. Identifique o fluxo afetado no código, começando pelo ponto de entrada e seus testes. Distinga a alimentação do catálogo comercial, o fluxo relacional de coleções e o preenchimento legado. Confirme quais contratos se aplicam antes de transferir regras entre fluxos ou propor orquestração para contêineres e conteúdos.
2. Delimite a alteração entre integração, normalização, validação, serviços, queries e operação. Reutilize clientes e normalizadores existentes. Quando houver impacto em vínculos, confira a identidade comercial, o mapeamento de `skin_id` para variantes e as regras de conflito e integridade aplicáveis.
3. Quando a alteração atingir o fluxo relacional de coleções, preserve o contrato de `docs/IMPORTS.md`: validação global antes da divisão em lotes, prévia sem acesso ao banco, confirmação antes de gravar e transações independentes com lote padrão de 100. Mantenha o controle da transação no chamador e a recuperação de conexão na camada operacional. Confira a fase da falha antes de aplicar a política de retry e contabilize apenas lotes confirmados. Diante de `COMMIT` incerto, siga o procedimento vigente de reconciliação manual antes de nova tentativa.
4. Proponha testes direcionados aos contratos afetados, incluindo, quando pertinentes, conflito antes da escrita, recusa da confirmação, rollback, repetição do lote e relatório parcial. Use mocks ou banco temporário isolado quando permitido e explicite o alcance das evidências. Toda execução no MySQL real é responsabilidade do desenvolvedor. Para mudança de esquema, apresente o SQL para revisão e aguarde a execução manual no Workbench, conforme `docs/DATABASE.md`.
5. Apresente o plano e aguarde aprovação explícita antes de implementar. Siga o fluxo de revisão, validação e aprovação final de `AGENTS.md`. Use as pendências do roadmap como contexto para o escopo aprovado.
