# Design — O # no meio da palavra não esconde comando do hook, e três falhas do gh

## Context

`shlex` trata `#` como comentário em qualquer posição e descarta o resto da linha; o shell só faz isso no começo de uma palavra. Assim `echo a#b && gh pr merge 1` chega ao hook como `echo a`. As outras três falhas estão em `SECRET_FILE`, `gh_api` e `gh_requests`.

## Approach

Em `python/aifw/shell.py`, com um ajuste em `python/aifw/hook_control.py`:

1. **Duas leituras do `#`.** O PowerShell abre comentário em lugares em que o bash não abre (`"ok"# nota`), e o hook não sabe qual shell vai rodar. `readings(command)` devolve a leitura do bash (`#` só no começo da palavra) e, quando ela difere, a leitura antiga (`#` em qualquer posição). `analyze`, `writing_text` e `simple_commands` juntam as duas; uma leitura ilegível conta como `opaque`, e `destructive` vale se qualquer pedido for destrutivo. Como a leitura antiga é a da `main`, nenhum comando fica mais livre.
2. **`#` colado a algo que o leitor separa.** `split_embedded` põe um `_` antes do `#` que vem logo depois de `$(...)`, crase, `))` ou um separador escapado (`\ #`), para ele continuar no meio da palavra. `writing_text`, que lê o texto cru, aplica a mesma regra.
3. `SECRET_FILE` ganha `gh/hosts.yml`, `GitHub CLI/hosts.yml` e `CLI/hosts.yml` em maiúsculas (o que sobra de `GitHub\ CLI` sem aspas). Vale também para a ferramenta Read e para a varredura de segredos.
4. `gh api graphql` só é leitura com ao menos um `query=` no comando, sem `mutation`, sem `--input` e com toda consulta inteira visível: tirados as strings, os comentários e os blocos `{}` e `()`, só sobram `query`/`fragment`, nomes e diretivas. Uma consulta que o leitor partiu nas aspas escapadas é remontada até as chaves fecharem. Todo o resto pede.
5. O atalho de ajuda exige que o primeiro nome seja um comando embutido do `gh` ou um tópico de ajuda dele.

## Decisions

- ADR-0084 (o 0083 é da PRAC-35). Revê a parte da ajuda do ADR-0082.
- Consulta GraphQL em variável ou substituição também pede, embora a tarefa só cite `@arquivo` e `--input`: é o mesmo caso, texto que o hook não vê.

## Risks and rollback

- Consulta GraphQL só de leitura guardada em arquivo ou variável passa a pedir; a saída é escrevê-la no comando.
- `gh <extensão> --help` passa a pedir.
- Um falso alarme do `#` que a `main` já dava continua (a leitura antiga ainda conta); a troca é não deixar nada mais livre.
- Um projeto com `gh/hosts.yml` próprio passa a ter a leitura negada.
- Rollback: `git revert` do commit de squash e `uv tool install --force .`. Nenhum dado é migrado.
