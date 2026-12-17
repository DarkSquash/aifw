# ADR-0068: Avaliador passa para o Decider V1.3

- Status: accepted
- Date: 2026-12-17
- Impact: L1
- Change: n/a

## Contexto

Issue PRAC-10. O avaliador usava o `perplexity/pplx-decider-v1.2` (out/2026). O Decider V1.3, lançado em 12/11/2026, tem o mesmo contrato da API de decisões do OpenRouter, é gratuito (`:free`) e tem latência mediana de 0,34 s.

Comparação em 2026-12-17 nos 31 pedidos com veredito humano (`.aifw/assessments/verdicts.jsonl`, regra de rota da época):

| Modelo | Acertos |
| --- | --- |
| Decider V1.2 | 29/31 |
| Drex Max v2 | 28/31 |
| Decider V1.3 | 26/31 |
| Gemini Decision 2 | 14/31 |

Descontado o piso do diff (casos 1 e 43, iguais em todos): V1.2 0 erros, Drex 1 (para baixo), V1.3 3 (dois para cima, um para baixo). Índices públicos: Artificial Analysis Decision Index v2.1 dá 70 ao V1.3; o índice da comunidade no Hugging Face (Decision Index 0.4.1) dá 67,7 ao V1.3 e 68,0 ao V1.2.

## Decisão

`DEFAULT_MODEL` passa a `perplexity/pplx-decider-v1.3:free`. O usuário escolheu o V1.3 (gratuito, mais rápido, sucessor mantido), aceitando a pequena perda medida.

## Consequências

- O endpoint `:free` pode ter limite de taxa e política de dados diferentes da versão paga (não verificado). Havendo falhas por limite, trocar para a versão paga.
- Registros antigos continuam marcados com o modelo v1.2.
- `spec.assessment.model` no `aifw.yaml` segue permitindo fixar outro modelo.

## Rollback

Reverter o commit, ou fixar `spec.assessment.model: perplexity/pplx-decider-v1.2` no `aifw.yaml`.
