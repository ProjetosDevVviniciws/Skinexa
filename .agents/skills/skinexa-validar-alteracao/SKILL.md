---
name: skinexa-validar-alteracao
description: Planeje ou execute a validação técnica de alterações no Skinexa, incluindo testes direcionados, regressão, revisão do diff e evidências para aprovação final.
---

# Validar alterações no Skinexa

Use os caminhos a seguir a partir da raiz do repositório. Consulte `AGENTS.md` para o fluxo de aprovações, `docs/TESTING.md` para os procedimentos e o alcance das evidências, `docs/STATUS.md` para o baseline e as pendências, e `pyproject.toml` para as ferramentas declaradas. Consulte `docs/ROADMAP.md` e os documentos técnicos pertinentes ao escopo.

1. No planejamento, associe os critérios de aceite aos contratos afetados e às verificações correspondentes. Indique os testes direcionados, a regressão completa quando aplicável e as validações manuais ou de CI previstas. Confirme a configuração de CI antes de contar com seus resultados.
2. Após a implementação aprovada, execute as verificações do plano com os comandos de `docs/TESTING.md`. Registre a revisão ou o diff avaliado, os comandos, os resultados e os totais do Pytest. Indique verificações bloqueadas ou pendentes e seu impacto no aceite. Identifique o que mocks e SQLite exercitaram e atribua evidências de MySQL/InnoDB somente às verificações manuais efetivamente realizadas pelo desenvolvedor.
3. Compare o diff com o escopo aprovado. Revise regressões, riscos, alterações fora do escopo, lacunas de teste e as docstrings em português das funções de teste novas ou modificadas. Preserve mudanças preexistentes. Após correções, repita as verificações afetadas e revise as partes alteradas. Submeta qualquer ampliação material a nova aprovação explícita do plano.
4. Apresente o resumo, os arquivos afetados, os resultados, os riscos, as limitações, as pendências e o próximo passo para aprovação final da versão revisada. Depois da aprovação final explícita, atualize somente a documentação autorizada conforme `AGENTS.md` e apresente o diff final. Registre novo baseline somente após regressão completa bem-sucedida e aprovação final. O desenvolvedor é responsável pelo commit e pelo push.
