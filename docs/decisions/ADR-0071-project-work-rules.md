# ADR-0071: Regras de trabalho do projeto no AIFW

- Status: accepted; a devolução da issue ao Merger foi acrescentada pelo [ADR-0085](ADR-0085-merger-comes-back.md); quem resolve o conflito foi revisto pelo [ADR-0087](ADR-0087-session-resolves-conflict.md); o agente de conflitos saiu pelo [ADR-0098](ADR-0098-remove-conflict-agent.md)
- Date: 2026-12-18
- Impact: L2
- Change: `project-work-rules`

## Contexto

PRAC-18. As regras de trabalho (issue da Multica em Em andamento e Em revisão, Merger, wakeup de conflito, idioma, push só por PR, lembrete pós-merge) viviam só nas instruções do projeto no Claude Projects e na memória local do Claude. Num outro projeto com AIFW elas não existem.

## Decisão

1. `aifw.yaml` ganha `spec.multica` (opcional): `workspace`, `project`, `mergerAgentId`, `conflictAgentId` e `cli`. Fica no `aifw.yaml`, versionado, porque ids de agente e workspace não são segredo e valem para o time.
2. A skill `aifw-workflow` ganha a seção "Trabalho com a Multica", que só vale com `spec.multica`, e a seção "Regras de trabalho" (idioma, "sim" ao plano, push só por PR, lembrete pós-merge).
3. `projects-instructions.md` deixa de dizer que o merge é sempre do usuário: com `spec.multica`, o Merger mergeia, exceto L3 CRITICAL.

## Consequências

- Não há código que chame a Multica: o comportamento é do agente, guiado pela skill.
- Um id errado no `aifw.yaml` atribui a issue ao agente errado; o schema só confere o formato.

## Reversão

Reverter o commit, ou remover `spec.multica` do `aifw.yaml`, o que desliga as regras da Multica no projeto.
