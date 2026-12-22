# Proposal — Fluxo mais leve: executor, testes em paralelo, falso alarme e CI

## Intent

Cortar tempo e consumo fora da revisão, com base na medição da PRAC-32 (conversas do AIFW desde 2026-12-16).

## Scope

1. `aifw-executor` e `aifw-quick` com lista `tools:` limitada.
2. Suíte em paralelo no gate `tests` e na CI, com `pytest-xdist` como dependência de desenvolvimento.
3. O hook deixa de tratar texto e comentário de um script Python como acesso externo.
4. CI uma vez por envio a um PR.

## Non-goals

- Mudar quem delega, quem revisa ou a regra do "sim".
- Mexer no JavaScript embutido, que continua lido pelo texto.
- Endurecer o hook contra código escondido de propósito.

## Acceptance

- Os dois subagentes têm `tools:` com Read, Edit, Write, Grep, Glob, Bash, PowerShell, Skill, Monitor e TaskStop, sem Agent nem MCP, e um executor real começa com menos de 35 mil tokens (hoje cerca de 66 mil).
- A suíte inteira passa em paralelo, no Windows e no Linux, três vezes seguidas no PC sem falha intermitente, em menos tempo que em série; os dois tempos ficam em `evidence/`.
- Um script Python que só grava um texto com "socket" ou "requests" não pede permissão; um que importa ou usa essas bibliotecas continua pedindo.
- Um envio a um PR gera uma execução da CI; os dois jobs `verify` continuam aparecendo como checks obrigatórios, e o push na `main` continua rodando a CI.
