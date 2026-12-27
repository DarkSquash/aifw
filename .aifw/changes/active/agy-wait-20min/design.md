# Design — Revisores externos: espera do agy de 20 min

## Context

Ver o ADR-0097.

## Approach

Trocar os dois números nos templates e conferir por teste que o laço cobre o limite.

## Decisions

O laço continua em chamadas de até 165 s, porque uma chamada em primeiro plano de subagente vai para segundo plano aos 180 s; só o número de repetições muda.

## Risks and rollback

Se o agy travar, o fallback demora até 20 min. Reverter o commit e rodar `aifw claude enable`.
