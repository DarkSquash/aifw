# ADR-0083: Fluxo mais leve: executor limitado, testes em paralelo, hook por AST e CI por PR

- Status: accepted
- Date: 2026-12-22
- Impact: L2
- Change: `lean-flow`, PRAC-35
- Revê: a parte da rede do hook em [ADR-0037](ADR-0037-agent-autonomy.md)

## Contexto

A medição da PRAC-32 mostrou tempo e consumo gastos fora da revisão: o `aifw-executor` herda todas as ferramentas da sessão e começa com cerca de 66 mil tokens (o `aifw-qa`, com lista limitada, com 26 mil); a suíte leva cerca de 4,5 min em série; o hook trata a palavra `socket` ou `requests` num texto ou comentário de um script Python como acesso externo; e a CI roda em `push` e em `pull_request`, duas vezes por envio a um PR.

## Decisão

- `aifw-executor` e `aifw-quick` declaram `tools: Read, Edit, Write, Grep, Glob, Bash, PowerShell, Skill, Monitor, TaskStop`, sem `Agent` e sem conectores MCP.
- `pytest-xdist` entra no extra `dev` e no `uv.lock`; o gate `tests` e o passo de teste da CI rodam `pytest -q -n auto`. `-n auto` fica fora do `addopts`, para o `pytest` avulso continuar funcionando sem o pacote.
- Em `inline_script`, o Python embutido (`python`, `python3`, `py`; `-c`, heredoc e arquivo lido) é lido com `ast` (`python_code`), e `NETWORK` vale para o código sem os comentários e sem o texto das strings inofensivas. Uma string (`str` ou `bytes`, também as partes de texto de uma f-string; a expressão dentro dela fica) só é esvaziada quando nenhuma chamada que a leva nos argumentos (posicionais ou por nome, em qualquer profundidade) está fora de `TEXT_CALLS` (`print`, `write`, `write_text`, `replace`, `count`, `find`, `startswith`, `endswith`, `search`, `match`, `findall`, `sub`, `len`) e ela está nos argumentos de uma delas, dentro de uma comparação ou solta como expressão (docstring). Qualquer outra string (atribuição, lista, `return`, valor padrão, decorator, argumento de outra chamada, receptor `"...".strip()` fora de uma delas) fica como está e o comando pede como na `main`: uma lista de chamadas que rodam código nunca termina, e a de chamadas inofensivas erra para o lado de perguntar. Cada `from m import n` ganha a linha `m.n` no texto lido, e `from http import client` (também entre parênteses ou com outros nomes) segue pedindo; é o único comando mais rígido que na `main`, e só fica mais solto o que cita a biblioteca em comentário ou em string inofensiva. Código que o `ast` não lê (`SyntaxError`, `ValueError`, `RecursionError`, `MemoryError`) ou que casa `RUNS_PROGRAMS` (`subprocess`, `importlib`, `__import__`, `exec`, `eval`) continua avaliado pelo texto inteiro. O JavaScript não muda. Não é uma defesa contra código escondido de propósito (`getattr(m, "sock" + "et")`).
- `ci.yml` limita `push` a `main`; `pull_request` fica como está. Os dois jobs `verify` mantêm o nome e continuam checks obrigatórios.

## Consequências

- O executor perde os conectores MCP: tarefa que precise de um fica com o agente principal ou, no caso de tela, com o `aifw-tester`. Faltando uma ferramenta de que precise, basta acrescentar o nome à lista.
- Quem clona o repositório roda `uv sync --extra dev` antes do gate `tests`, senão o `pytest` recusa `-n`.
- Teste que dependa de ordem ou de estado compartilhado passa a falhar em paralelo e é corrigido, não excluído.
- Um script Python que só grava um texto com `socket` não pede mais permissão; um que importa ou usa a biblioteca continua pedindo.
- Uma branch sem PR não tem CI até o PR abrir.

## Reversão

`git revert` do commit de squash, `aifw claude enable` para regerar os subagentes e `uv tool install --force .` para o hook. Só o gate e a CI voltam ao comando em série sem reverter o resto.
