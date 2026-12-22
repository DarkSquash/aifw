# Proposal — O # no meio da palavra não esconde comando do hook, e três falhas do gh

## Intent

Fechar quatro falhas antigas do hook (PRAC-39) em que um comando que escreve, ou que mostra o token do GitHub, passa sem pergunta.

## Scope

- `lex`: `#` só abre comentário no começo de uma palavra.
- `SECRET_FILE`: o `hosts.yml` da pasta de configuração do `gh` conta como arquivo de segredo.
- `gh api graphql`: só é leitura quando a consulta está escrita no comando.
- `gh ... -h` e `--help`: só valem como ajuda depois de um comando embutido do `gh`.

## Non-goals

- Outras falhas de comentário achadas na investigação e que já existem na `main`: comentário terminado em `\`, apóstrofo dentro de comentário antes de um `$(...)` em outra linha, `<<EOF` dentro de comentário e o comentário de bloco `<# #>` do PowerShell.
- `hosts.yml` citado sem a pasta (`cd ~/.config/gh && cat hosts.yml`) ou em `GH_CONFIG_DIR` próprio: o nome sozinho é comum em outros projetos.
- Alias do `gh` aninhado num comando embutido (`gh pr <alias> -h`).
- A leitura de Python embutido (`inline_script`), que é da PRAC-35.

## Acceptance

- Cada exemplo da PRAC-39 pede confirmação ou é negado, com teste.
- `ls # nota` segue ignorando o comentário, inclusive logo depois de `;`.
- Consulta GraphQL escrita no comando segue livre, com variáveis (`-F o=x`) inclusive.
- `gh --help`, `gh pr merge -h` e `gh gist create --help` seguem livres.
- Na comparação em lote com o `shell.py` da `main`, nenhum comando fica mais livre, salvo falso alarme do próprio `#`.
