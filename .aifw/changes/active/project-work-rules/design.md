# Design — Regras de trabalho do projeto no AIFW

## Context

As regras vivem hoje nas instruções do projeto no Claude Projects e na memória do Claude da máquina do usuário. Num outro projeto com AIFW elas não existem. A skill `aifw-workflow` já manda atribuir a issue ao Merger, mas não fala de Em andamento, do wakeup do Craude nem traz os ids, e `projects-instructions.md` ainda diz que o merge é sempre do usuário.

## Approach

1. Schema: `spec.multica` opcional, `additionalProperties: false`, obrigatórios `workspace`, `project`, `mergerAgentId`, `conflictAgentId` (strings não vazias), opcional `cli` (string, padrão `multica`).
2. Skill: seção nova "Trabalho com a Multica" logo depois de "Mudanças e evidências", lendo os valores de `spec.multica`; o item atual sobre o Merger passa a apontar para ela. Linhas gerais (idioma, push, assinatura, lembrete pós-merge) entram na seção "Entrada e escopo" ou numa seção "Regras de trabalho".
3. `projects-instructions.md`: texto genérico, sem ids.
4. `aifw.yaml` deste repo com os valores reais.
5. Testes: schema (aceita, recusa chave desconhecida e id vazio, aceita sem o bloco); a skill e o texto de `aifw claude projects` trazem as frases-chave.

## Decisions

- Config em `aifw.yaml` (versionado), porque ids de agente e workspace não são segredo e valem para o time do projeto. ADR-0071.
- Sem código que fale com a Multica: o comportamento é do agente, guiado pela skill.

## Risks and rollback

- Risco: o agente seguir a regra num projeto sem Multica. Mitigação: a seção diz explicitamente que só vale com `spec.multica`.
- Risco: um id errado no `aifw.yaml` atribuir a issue ao agente errado; o schema só confere formato.
- Rollback: reverter o commit; ou remover `spec.multica` do `aifw.yaml`, o que desliga as regras da Multica no projeto.
