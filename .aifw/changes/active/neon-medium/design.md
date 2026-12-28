# Design — Neon em reasoning médio

## Context

O id do modelo é texto: o `aifw.yaml` o guarda e os invólucros o passam a `agy --model`. Nenhum código Python depende do valor.

## Approach

Trocar `gemini-4-neon-high` por `gemini-4-neon-medium` nos textos em vigor e nos testes. Projetos com `externalModel` próprio não mudam; os demais recebem o padrão novo no próximo `aifw claude enable`.

## Decisions

ADR-0107 registra o padrão novo e revê o item 4 do ADR-0069.

## Risks and rollback

O reasoning médio pode achar menos defeitos que o alto; isso não foi medido. Para voltar, reverta o PR ou ponha `gemini-4-neon-high` em `spec.review.externalModel`.
