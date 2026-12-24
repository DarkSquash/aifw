# ADR-0088: Documentos do projeto no intake e corte de modelos e do relatório do avaliador

- Status: accepted
- Date: 2026-12-24
- Impact: L2
- Change: `intake-documents`, PRAC-53
- Revê: [ADR-0076](ADR-0076-audit-cuts-decisions.md) (`assess report`, `assess verdict` e `criticalDemoted`), [ADR-0057](ADR-0057-remove-assess-eval.md) (item 2), [ADR-0023](ADR-0023-task-assessor-shadow.md) (item 5, vereditos), [ADR-0043](ADR-0043-assessor-metrics-and-nesting-check.md) (métrica `criticalDemoted` do relatório), [ADR-0031](ADR-0031-automatic-task-assessment.md) (o veredito da pessoa) e [ADR-0048](ADR-0048-classification-and-five-roles.md) (`assess verdict` no item 7)

## Contexto

O intake não perguntava por documento nenhum: a Constituição cita C4, contratos de API, runbook e observabilidade, mas nada cobrava, e design tokens e Storybook não eram citados. Sete modelos não tinham uso, o último veredito do avaliador é de 2026-10-22, e o fechamento de mudança repetia checagens que `spec status --set ready` e `spec archive` já fazem.

## Decisão

1. O Charter ganha `documents`, lista de `{id, path}` com id fechado; `[]` quer dizer nenhum. O intake pergunta enquanto a chave falta.
2. O gate `project-documents` (`audit`) avisa o que falta: no começo do projeto ainda não há API nem tela para documentar. O conteúdo não é conferido.
3. Cada documento é escrito na mudança que cria ou altera a parte dele.
4. Saem os sete modelos sem uso, `assess report` e `assess verdict`. O avaliador e `change assess` ficam.
5. `spec status --set ready` mostra cada bloqueio por inteiro, e o fechamento deixa de pedir `spec validate`, `spec analyze` e `spec sync`.

## Consequências

- Projeto com intake pronto volta a incompleto até responder `documents`; o Charter aprovado continua aprovado.
- Um `aifw` antigo recusa o Charter com o campo novo: atualize antes de responder.
- A entrada `assess verdict` das aprovações em `shell.py` fica para uma mudança do núcleo do hook.

## Reversão

Reverter o commit do squash e apagar a chave `documents` dos Charters que a tiverem.
