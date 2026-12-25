# ADR-0083: Fluxo mais leve: executor limitado, testes em paralelo e CI por PR

- Status: accepted; com `opaqueCode: allow`, o alarme falso de rede em código deixou de pedir pelo [ADR-0090](ADR-0090-ask-only-what-matters.md)
- Date: 2026-12-22
- Impact: L2
- Change: `lean-flow`, PRAC-35

## Contexto

A medição da PRAC-32 mostrou tempo e consumo gastos fora da revisão: o `aifw-executor` herda todas as ferramentas da sessão e começa com cerca de 66 mil tokens (o `aifw-qa`, com lista limitada, com 26 mil); a suíte leva cerca de 4,5 min em série; e a CI roda em `push` e em `pull_request`, duas vezes por envio a um PR.

## Decisão

- `aifw-executor` e `aifw-quick` declaram `tools: Read, Edit, Write, Grep, Glob, Bash, PowerShell, Skill, Monitor, TaskStop`, sem `Agent` e sem conectores MCP.
- `pytest-xdist` entra no extra `dev` e no `uv.lock`; o gate `tests` e o passo de teste da CI rodam `pytest -q -n auto`. `-n auto` fica fora do `addopts`, para o `pytest` avulso continuar funcionando sem o pacote.
- `ci.yml` limita `push` a `main`; `pull_request` fica como está. Os dois jobs `verify` mantêm o nome e continuam checks obrigatórios.

## Consequências

- O executor perde os conectores MCP: tarefa que precise de um fica com o agente principal ou, no caso de tela, com o `aifw-tester`. Faltando uma ferramenta de que precise, basta acrescentar o nome à lista.
- Quem clona o repositório roda `uv sync --extra dev` antes do gate `tests`, senão o `pytest` recusa `-n`.
- Teste que dependa de ordem ou de estado compartilhado passa a falhar em paralelo e é corrigido, não excluído.
- Uma branch sem PR não tem CI até o PR abrir.

## Alternativa descartada

Ler o Python embutido com `ast` para não pedir confirmação por nome de rede em texto ou comentário. A revisão achou comandos que deixavam de pedir (`page.evaluate` com `fetch` em várias linhas, entre outros) em duas versões seguidas, então o hook continua lendo o texto inteiro e o alarme falso fica.

## Reversão

`git revert` do commit de squash, `aifw claude enable` para regerar os subagentes e `uv tool install --force .` para os templates, que vêm do pacote instalado. Só o gate e a CI voltam ao comando em série sem reverter o resto.
