# ADR-0082: O hook só trata como leitura o que conhece do gh

- Status: accepted; o comando do `gh` desconhecido passou a ser negado com `remoteMutation: branches`, e a publicação por gist segue `externalServices.writes`, pelo [ADR-0108](ADR-0108-hook-allows-or-denies.md)
- Date: 2026-12-22
- Impact: L2
- Change: `gh-unknown-writes`, PRAC-34
- Revê: a parte do `gh` do [ADR-0037](ADR-0037-agent-autonomy.md)
- Emenda: o [ADR-0084](ADR-0084-hook-comment-and-gh-gaps.md) restringiu `--help` e `-h` ao que vem depois de um comando embutido do `gh`; depois de alias ou extensão pedem.

## Contexto

O ramo `gh` de `shell.py` tratava como leitura todo comando fora de `api`, `pr`, `issue`, `repo`, `release` e `workflow`: era uma lista de escritas conhecidas, e o que faltava nela passava. `gh gist create`, `gh secret set`, `gh ssh-key add` e `gh extension install` rodavam sem pergunta em qualquer configuração. Como `github` está na allowlist deste repositório, contar essas escritas só como `external-write` ainda as liberaria. Além disso, `gh -R o/r pr merge 1` escapava da confirmação do merge, `gh auth status --show-token` mostrava o token, e opções coladas ao valor (`curl -dx`, `-sXPOST`, `gh api -fk=v`) escapavam da detecção de escrita.

## Decisão

- A classificação passa a ser uma lista de leituras, não de escritas: `search`, `status`, `browse`, `co`, `completion`, `help`, `version`, `licenses`, `--help` ou `-h` no fim do comando, só quando antes dele há apenas nomes de comando (uma opção, mesmo escondida em `$(...)` ou `{-t,}`, pode tomá-lo como valor), um grupo sem subcomando (`gh gist`) e os subcomandos `list`, `ls`, `view`, `watch`, `get`, `check`, `verify`, `search`, `download`, `logs`, `status` e afins de um grupo embutido do gh (`gist`, `secret`, `run`, `project` e os demais; um grupo desconhecido, como uma extensão ou alias, pede). Comando novo do `gh`, alias e extensão pedem em vez de passar.
- `gh gist create|new|edit` é `external-write` do GitHub mais `publish`. `gh gist clone`, `extension install|upgrade` e `skill install|update` são `install`. `gh run rerun|cancel`, `label create|edit` e `discussion create|comment|edit` são `external-write` do GitHub e seguem `externalServices.writes`. O resto pede pelo mesmo par que `github_write` já usa para a API fora de discussão (`external-write` mais `git-remote` protegido).
- `run rerun` segue a allowlist para o Auto-fix não parar à espera da pessoa. Reexecutar um workflow de deploy também roda sem pergunta, como antes.
- `-R X`, `-RX`, `--repo X` e `--repo=X` saem antes de achar comando e subcomando; `-r` minúsculo não é repo. `auth token`, `auth status` com `-t` ou `--show-token` (com qualquer valor) e `config get` de uma chave com `token` (`oauth_token`) são leitura de segredo e negados. `gh discussion comment --delete` apaga o comentário e pede, como as demais exclusões. Os aliases oficiais dos grupos (`ext`, `cs`, `skills`, `agent`, `at`, `rs`) valem como o grupo.
- Um ajudante lê opções curtas agrupadas (letra e valor, colado ou na palavra seguinte) e é usado em `gh api` e `curl`; `curl -x` é proxy, não método. `wget --method`, `--body-data`, `--body-file` e `Invoke-RestMethod -Method:Post` também contam como escrita.
- `pr`, `issue`, `repo`, `release` e `workflow` ficam como estavam, inclusive o merge pedindo com `writes: denied` (ADR-0080). As leituras do `gh` seguem `read-only`, então não mudam a regra do commit misto (ADR-0078).
- Os textos de confirmação do push protegido e da publicação citam conta e configurações do GitHub, pacote, release e gist.

## Consequências

- Uma leitura do `gh` fora da lista passa a pedir; a correção é incluí-la em `GH_READ_TOP` ou `GH_READ_SUB`. `gh repo autolink list`, `deploy-key list` e `read-file` já pediam e continuam pedindo.
- Com `externalServices.writes: denied`, as escritas do `gh` são negadas; a instalação continua pedindo.
- `gh --help`, `gh <comando> --help`, `-h` no fim (só com nomes de comando antes) e um grupo sem subcomando passam (só mostram ajuda), inclusive para comandos que escrevem.
- Não cobre abreviações de parâmetro do PowerShell (`-Me Post`), a escrita em PR e comentário com `denied` (ADR-0080) nem as ferramentas MCP do GitHub.

## Reversão

Reverter o commit e reinstalar com `uv tool install --force .`. Nenhum dado é migrado.
