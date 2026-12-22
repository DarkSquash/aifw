# Design — Atrasos da revisão: Gemini, espera do QA e commit com escrita

## Context

Ver as causas em `proposal.md`. O invólucro não pode redirecionar saída, e copiar um diff de 100 KB com a ferramenta Write custaria minutos, então o pacote referencia arquivos em vez de embutir o conteúdo.

## Approach

- Templates: o passo 2 manda descobrir os nomes com Glob e listá-los um a um, e traz o bloco "Regras de leitura" que vai no pacote. O passo 3 passa a `timeout 600` e ao laço `for i in $(seq 1 33)` com `grep -qE '"status"|^\[exited with code'`, repetido até 4 vezes: a chamada Bash em primeiro plano de um subagente vai para segundo plano aos 180 s.
- QA: mesmo laço sobre a saída do `validate`, esperando `exited with code`.
- Hook: em `item_findings`, o ramo `commit` nega só sob `commits: allow` quando o commit é misto e outra parte da linha é `filesystem-write` ou `opaque` (deny, com a orientação); o resto do misto e `commits` diferente de `allow` seguem `ask`, como hoje.

## Decisions

- Negar em vez de pedir: a orientação chega ao agente na hora e ele refaz em duas chamadas, sem esperar a pessoa. Nada que antes pedia passa a rodar sem pergunta.
- Não usar `--settings` nem regra de permissão do `agy`: o Gemini continua sem rodar comando.
- 600 s em vez de 300 s: as revisões completas medidas levaram 328 e 329 s.

## Risks and rollback

- Quem hoje confirma à mão o commit ao lado de escrita local ou de script passa a ver uma negação; a saída é separar as chamadas.
- Uma revisão que estoura 600 s custa 10 min antes do fallback, contra até 10 min das duas tentativas de 300 s de hoje.
- Reversão: reverter o commit e rodar `aifw claude enable`.
