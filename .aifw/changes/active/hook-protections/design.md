# Design — Proteções do hook

## Context

`protected_push` lê a branch atual na raiz do projeto antes de o comando rodar. `SECRET_FILE` e `deploy` são listas fixas. `logical_lines` junta `\` e quebra de linha antes de saber se estão num comentário. A PRAC-51 (ADR-0090) já está na `main` e na branch: os comandos dentro de `npx` e afins são julgados como o direto, `--force-with-lease` para branch de trabalho roda e `wrangler deploy` já pede.

## Approach

1. **Push** (`shell.py` e `hooks.py`): `reading_requests` já acompanha o `cd`. Passa a anotar em cada push a pasta (`cd` mais `-C`) e a branch deixada pelo último `checkout` ou `switch` daquela pasta na linha: um nome, o nome criado por `-b`, `-B`, `-c` ou `-C`, ou desconhecida. `git checkout <nome>` só troca de branch quando o nome é uma branch local ou remota; senão é arquivo. `protected_push` roda o git nessa pasta e usa essa branch. Pasta que não se resolve: o destino explícito é comparado com a branch padrão do projeto; sem destino, pede. Uma troca só vale sozinha para um push ligado a ela por uma corrente só de `&&`, no mesmo nível (sem entrar em subshell, bloco ou `if`, nem sair deles) e que não venha depois de `||`, `|` ou `!`. Fora disso o hook guarda todos os lugares por onde a linha passou, inclusive o inicial, julga o push em cada um e pede se um deles pedir. Subshell fechada devolve a pasta, também com redirecionamento. Push dentro de `{ }` ou `$( )` é julgado pelos lugares de quando o bloco aparece, não pelos do fim da linha. A regra da ADR-0090 fica igual: `--force-with-lease` com destino ilegível pede.
2. **Arquivos de segredo** (`SECRET_FILE`): nomes novos no mesmo padrão, só para o hook; o gate de segredos do `aifw validate` (`secrets.py`) continua com a lista de antes. O `.npmrc` conta só com `~`, `$HOME`, `%USERPROFILE%` ou caminho absoluto fora do projeto.
3. **Variáveis de segredo**: `echo`, `printf`, `Write-Output`, `Write-Host` e a variável sozinha no PowerShell, quando a saída não vai para outro comando. Contam nomes terminados em `API_KEY`, `ACCESS_KEY`, `SECRET_KEY`, `PRIVATE_KEY`, `TOKEN`, `SECRET`, `PASSWORD` ou `PASSWD`. `${X:+...}` e `${#X}` não mostram o valor. As aspas e os escapes são lidos pelas regras de um shell só: PowerShell quando a linha usa `$env:` ou um cmdlet, bash nos outros casos. Grupos `( )` e `{ }` são lidos comando a comando.
4. **Deploys** (`deploy`): uma tabela de programa e subcomandos, com as opções que tornam a chamada local ou simulada. O `npx` já funciona pelo `runner_commands` da PRAC-51; nada novo ali.
5. **Comentário** (`logical_lines` e `simple_commands`): a junção de linhas passa por uma função só, que não junta quando a barra está depois de um `#` que abre comentário na leitura do bash.
6. **MCP**: só documentação.

## Decisions

- ADR-0093 (0090 a 0092 estão reservados por outras mudanças). Emenda ADR-0037, ADR-0072, ADR-0084 e ADR-0090.
- MCP fica fora do hook: ele não sabe se uma chamada lê ou escreve, e pedir em todas contraria a decisão da PRAC-51 de só pedir o que importa.

## Risks and rollback

- Uma branch com o nome de um arquivo pode ser lida como troca de branch; o efeito é julgar o push por ela.
- Uma variável com nome de segredo que não é segredo deixa de ser mostrada; `${X:+sim}` confere se ela existe.
- Rollback: reverter o commit do PR. Sem migração de dados.
