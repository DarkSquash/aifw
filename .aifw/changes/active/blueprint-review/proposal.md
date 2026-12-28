# Proposal — Conteúdo do mapa do projeto conferido e mantido em dia

## Intent

Hoje o aifw só vê se as sete seções de `docs/project-blueprint.md` têm texto, e manter o mapa em dia é uma regra das skills que nada impõe (PRAC-72). A mudança faz um revisor independente conferir o conteúdo antes da aprovação do intake e faz o gate da revisão cobrar o mapa em cada mudança L2/L3.

## Scope

- `aifw intake approve` exige `.aifw/intake-review.md`, a conferência do `aifw-qa` sobre o Charter e o mapa atuais, sem reprovação.
- O gate `independent-review` exige a linha `Mapa:` quando o projeto tem o mapa.
- Subagente `aifw-qa`, referências da skill, documentação, ADR-0101, migração e CHANGELOG.

## Non-goals

- Mudança no hook e nas instruções do Merger.
- Gate para mudanças sem pasta (risco baixo ou médio): nelas a regra continua só nas skills.
- Conferir de novo projetos já aprovados.
- Escrever o mapa do próprio aifw (PRAC-64).

## Acceptance

1. Com o mapa preenchido e sem a conferência, `aifw intake approve` falha com `NOT_READY`, não altera o Charter e diz o que falta.
2. Conferência reprovada, sem a linha `Resultado:`, ou feita sobre outra versão do Charter ou do mapa também é recusada; com a versão atual e aprovada (com ou sem ressalvas), a aprovação passa.
3. Um Charter já aprovado continua aprovado e completo sem a conferência.
4. Com o mapa no projeto, `validate --change` de L2/L3 bloqueia sem a linha `Mapa:` ou com `Mapa: desatualizado`, e passa com `Mapa: atualizado` ou `Mapa: sem efeito`. Sem o mapa, nada muda.
5. Nenhum texto em vigor diz que o conteúdo do mapa não é julgado ou que nada cobra a atualização dele nas mudanças L2/L3.
