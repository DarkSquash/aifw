# Proposal — Limite de cinco tentativas em impasse, revisão e recusa do Merger

## Intent

A pessoa quer ser chamada só na quinta falha, e não antes, quando uma correção, uma revisão independente ou um PR não passa.

## Scope

| Limite | Hoje | Proposto |
| --- | --- | --- |
| Impasse em L0/L1 | 5 tentativas distintas | 5 (igual) |
| Impasse em L2/L3 | 2 tentativas distintas | 5 |
| Reprovação da revisão independente | para na 3ª | para na 5ª |
| Recusa do Merger no mesmo PR | pergunta na 3ª | pergunta na 5ª |

Com o mesmo número em todos os níveis, a condição por impacto sai de `record_attempt`.

## Non-goals

- Repetir a mesma estratégia continua abrindo o impasse na hora.
- A primeira falha continua parando alterações destrutivas (`SUSPECTED`).
- O aviso do hook na segunda falha do mesmo teste continua sugerindo `aifw impasse open`.
- O limite não vira opção de configuração.
- Nenhum arquivo do hook muda.

## Acceptance

- Em L0, L1, L2 e L3, quatro tentativas distintas sem sucesso deixam o caso `SUSPECTED`; a quinta o deixa `OPEN` com `distinct-attempt-limit`.
- Estratégia repetida sem sucesso ainda abre o caso na hora, em qualquer nível.
- `CONSTITUTION.md` §10, `docs/`, a skill e `templates/claude/projects-instructions.md` dizem cinco nos três limites, e nenhum texto em vigor ainda diz duas ou terceira.
- A suíte e os gates passam.
