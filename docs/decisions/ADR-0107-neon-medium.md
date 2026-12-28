# ADR-0107: Neon em reasoning médio

- Status: accepted
- Date: 2026-12-28
- Impact: L2
- Change: `neon-medium`, PRAC-80
- Revê em parte: [ADR-0069](ADR-0069-cascade-new-roles.md)

## Contexto

O usuário pediu que o Neon rode em reasoning médio, não alto. O `agy models` lista `gemini-4-neon-medium`, e uma chamada curta em modo plano respondeu com `status: SUCCESS`.

## Decisão

O padrão de `spec.review.externalModel` passa a ser `gemini-4-neon-medium`, no `aifw.yaml` deste repositório e nos invólucros `aifw-security` e `aifw-adversary`. O `effort: high` dos subagentes Sonnet não muda.

## Alternativas recusadas

- Trocar só o `aifw.yaml` deste repositório: os outros projetos seguiriam no padrão alto.

## Consequências

- O efeito na qualidade da revisão não foi medido.
- Projeto com `externalModel` próprio não muda; os demais recebem o padrão novo no próximo `aifw claude enable`.

## Reversão

Pôr `gemini-4-neon-high` em `spec.review.externalModel`, ou reverter o commit, `uv tool install --force .` e `aifw claude enable`.
