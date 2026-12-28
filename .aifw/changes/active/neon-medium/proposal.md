# Proposal — Neon em reasoning médio

## Intent

A pessoa pediu que o Neon rode sempre em reasoning médio, não alto. O `agy models` lista `gemini-4-neon-medium`, e uma chamada curta em modo plano respondeu com `status: SUCCESS`.

## Scope

O id em `spec.review.externalModel` do `aifw.yaml`, o padrão citado nos invólucros `aifw-security` e `aifw-adversary` e em `docs/claude-code.md`, os testes, o ADR-0107 e o CHANGELOG.

## Non-goals

O `effort: high` dos subagentes Sonnet que chamam o `agy`, o tempo de espera e o texto histórico (ADR-0069, mudanças arquivadas).

## Acceptance

- `aifw.yaml` e os dois templates usam `gemini-4-neon-medium`.
- `gemini-4-neon-high` só resta no ADR-0069, no ADR-0107, no CHANGELOG e em `.aifw/changes/`.
- `tests_python/test_cascade_new_roles.py` passa.
