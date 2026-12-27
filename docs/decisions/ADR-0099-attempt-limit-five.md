# ADR-0099: A pessoa é chamada só na quinta falha

- Status: accepted
- Date: 2026-12-27
- Impact: L3
- Change: `attempt-limit-five`, PRAC-68
- Revê em parte: [ADR-0038](ADR-0038-role-subagents.md), [ADR-0076](ADR-0076-audit-cuts-decisions.md) e [ADR-0085](ADR-0085-merger-comes-back.md)

## Contexto

A pessoa pediu para ser chamada só na quinta falha quando uma correção, uma revisão ou um PR não passa. Eram quatro limites: impasse em L0/L1 na quinta tentativa distinta; impasse em L2/L3 na segunda; reprovação da revisão independente na terceira; recusa do Merger no mesmo PR na terceira.

## Decisão

- Os quatro limites passam a ser cinco. No código, `record_attempt` deixa de olhar o impacto; a revisão e o Merger são instruções lidas pela sessão.

## Alternativas recusadas

- Limite configurável por projeto: ninguém pediu ajuste.
- Manter 2 em L2/L3: contraria o pedido.
- Manter o Merger em três: contraria o pedido.

## Consequências

- Custo: até três tentativas a mais em L2/L3 e até duas rodadas a mais de revisão ou de Merger antes de a pessoa ser chamada.
- Estratégia repetida ainda abre o impasse na hora, e a primeira falha ainda para alterações destrutivas.
- As instruções do Claude Projects são cópia e precisam ser coladas de novo.

## Reversão

Reverter o commit. Casos já gravados não mudam de estado.
