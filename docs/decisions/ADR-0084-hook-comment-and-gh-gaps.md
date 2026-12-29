# ADR-0084: O `#` no meio da palavra não esconde comando do hook, e três falhas do `gh`

- Status: accepted; a barra no fim de um comentário deixou de juntar a linha seguinte pelo [ADR-0093](ADR-0093-hook-protections.md); com `remoteMutation: branches`, a consulta GraphQL em arquivo ou variável e o alias do `gh` passaram a ser negados, pelo [ADR-0108](ADR-0108-hook-allows-or-denies.md)
- Date: 2026-12-22
- Impact: L2
- Change: `hook-hash-and-gh-gaps`, PRAC-39
- Revê: a parte da ajuda (`--help`, `-h`) do [ADR-0082](ADR-0082-gh-unknown-writes.md)

## Contexto

O `shlex` trata `#` como comentário em qualquer posição e descarta o resto da linha; o shell só faz isso no começo de uma palavra. `echo a#b && gh pr merge 1` chegava ao hook como `echo a`, e o merge passava. Outras três falhas: o `hosts.yml` da pasta de configuração do `gh`, que guarda o token, não contava como arquivo de segredo; `gh api graphql` valia como leitura mesmo com a consulta num arquivo (`-F query=@m.graphql`, `--input`) ou numa variável, onde o hook não vê se é uma mutação; e `gh <alias> -h` valia como ajuda, embora o alias possa rodar qualquer coisa.

## Decisão

- `readings(command)` devolve a leitura do bash (`#` só abre comentário no começo de uma palavra) e, quando `#` faz a leitura antiga diferir, também a antiga (`#` em qualquer posição, a da `main`). O PowerShell abre comentário em `"ok"# nota`, e o hook não sabe qual shell roda. `analyze` junta os pedidos das duas, cada uma com seu estado; leitura ilegível conta como `opaque`. `hook_control.writing_text` percorre as duas. `ls # nota` e `ls;# nota` seguem ignorando o comentário.
- `split_embedded` põe um `_` antes do `#` que vem logo depois de `$(...)`, `<(...)`, crase, bloco `{}`, `))` ou separador escapado (`\ #`), para ele ficar dentro da palavra.
- `SECRET_FILE` ganha `gh/hosts.yml`, `GitHub CLI/hosts.yml` e `CLI/hosts.yml` só em maiúsculas (o que sobra de `GitHub\ CLI` sem aspas). Vale para a ferramenta Read e para os comandos que mostram o conteúdo, que usam o mesmo padrão. `inventory/hosts.yml` segue livre.
- `gh api graphql` só é leitura com ao menos um `query=`, sem `mutation`, sem `--input` e com toda consulta inteira visível: tirados os comentários e os blocos `{}` e `()`, só sobram `query`/`fragment` e nomes. Pede a consulta que vem inteira ou em parte de fora das chaves (`@arquivo`, `--input`, `$(cat arquivo)`, `$VAR` ou argumento solto no lugar da consulta, como `-f "$Q"`) e a chamada sem consulta, porque o hook não vê o que roda. `$VAR` dentro de `{}` ou `()` e um campo extra em variável (`-F "$Q"`) ao lado de uma consulta escrita seguem como leitura. Variáveis (`-F o=x`) seguem livres.
- O atalho de ajuda do ADR-0082 passa a exigir que o primeiro nome seja um comando embutido do `gh` ou um tópico de ajuda dele (`GH_READ_TOP` e `GH_GROUPS` mais `api`, `auth`, `pr`, `release`, `repo`, `workflow`, `issue`, `copilot`, `environment`, `exit-codes`, `reference` e afins); `gh --help` e `gh -h` sozinhos seguem livres. O `gh` não deixa alias nem extensão usar o nome de um comando embutido.

## Consequências

- Consulta GraphQL só de leitura guardada em arquivo ou variável passa a pedir; a saída é escrevê-la no comando. `gh <extensão> --help` e `gh <alias> -h` passam a pedir.
- Os falsos alarmes do `#` que a `main` já dava continuam, porque a leitura antiga ainda conta: a troca é não deixar nada mais livre.
- Um `gh/hosts.yml` de um projeto também é negado, e a varredura de segredos o acusa; `hosts.yml` por glob (`~/.config/gh/*.yml`) não é coberto.
- `\ #` depois de um caminho do Windows é lido como espaço escapado, então `ls C:\temp\ # don't` conta como ilegível. `#` dentro de aspas escapadas (`\"fix #12\"`) ainda pede.
- `query='{...}' $ARGS` e `$(...)` dentro das chaves seguem como leitura.
- Um commit na mesma linha de um comando com `#` colado e texto em várias linhas pode ser negado; a saída é separar as chamadas.
- Durante um impasse, um comando que junta exclusão e código que o hook não lê (`eval "$X"; rm -rf build`) passa a contar como destrutivo, com ou sem `#`; antes o `opaque` escondia isso. Fora de impasse nada muda.
- `runs_tests` e `verification_visible` contam um teste só quando as duas leituras o veem (e, em `verification_visible`, o deixam visível); uma leitura ilegível ou sem teste não vale como verificação, como na `main`.
- `query=$'...'` pede. `gh co` pode ser redefinido pela pessoa e valer como alias.
- Não cobre outras falhas de comentário que já existiam: comentário terminado em `\`, apóstrofo dentro de comentário antes de um `$(...)` em outra linha, `<<EOF` dentro de comentário e o comentário de bloco `<# #>` do PowerShell.
- Não cobre o `hosts.yml` citado sem a pasta (`cd ~/.config/gh && cat hosts.yml`) nem em `GH_CONFIG_DIR` próprio: o nome sozinho é comum em outros projetos.
- Não cobre alias do `gh` aninhado num comando embutido (`gh pr <alias> -h`) nem a leitura de Python embutido (`inline_script`), que é da PRAC-35.

## Reversão

Reverter o commit e reinstalar com `uv tool install --force .`. Nenhum dado é migrado.
