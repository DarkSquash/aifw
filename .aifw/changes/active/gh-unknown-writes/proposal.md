# Proposal — Escritas do gh deixam de passar como leitura

## Intent

O ramo `gh` de `python/aifw/shell.py` trata como leitura todo comando fora de `api`, `pr`, `issue`, `repo`, `release` e `workflow`. Reproduzido na main em `240393e` pela classificação, sem executar os comandos: `gh gist create`, `gh secret set`, `gh ssh-key add`, `gh extension install` e outros passam sem pergunta em qualquer configuração. `gh -R o/r pr merge 1` escapa da confirmação do merge, e `gh auth status --show-token` mostra o token (PRAC-34).

## Scope

- Só roda como leitura o que o hook conhece como leitura; comando desconhecido do `gh`, inclusive alias e extensão, pede confirmação.
- `gh gist create`, `new` e `edit` contam como publicação: pedem sempre e são negados com dados `confidential` ou `restricted`.
- `gh gist clone`, `gh extension install|upgrade` e `gh skill install|update` contam como instalação.
- `gh run rerun|cancel`, `gh label create|edit` e `gh discussion create|comment|edit` são escrita externa no GitHub e seguem `externalServices.writes`: com `github` na allowlist, rodam.
- As demais escritas (secret, variable, chaves, `run delete`, `cache delete`, project, codespace, agent-task, copilot, alias, config, auth) pedem confirmação.
- Com `externalServices.writes: denied`, essas escritas são negadas; a instalação continua pedindo.
- `-R`/`--repo` antes ou no meio do comando não muda a classificação.
- `gh auth status --show-token` (`-t`) é negado, como `gh auth token`.
- As formas coladas de escrita contam como a forma separada: `gh api -fk=v`, `-Fk=v`, `-iXDELETE`; `curl -dx`, `-Fa=b`, `-Tf`, `-sXPOST`, `-sX POST`, `-sd x`, `--request=POST`; `wget --method=POST`, `--method POST`, `--body-data`, `--body-file`; `Invoke-RestMethod -Method:Post`. Acréscimo pedido na revisão da PRAC-33 e incluído na aprovação de 2026-12-22.
- Os dois textos de confirmação passam a citar gist, conta e configurações do GitHub.

## Non-goals

- As regras de `gh pr`, `issue`, `repo`, `release`, `workflow` e `gh api` não mudam, salvo pelo `-R` e pelas formas coladas.
- Abreviações de parâmetro do PowerShell (`-Me Post`).
- PR e comentário com `writes: denied`: PRAC-33.
- Ferramentas MCP do GitHub.

## Acceptance

- Os comandos de escrita acima pedem confirmação com a política deste repositório (`writes: allowlist`, `github` na allowlist).
- `gh gist create` é negado com `writes: denied` e com dados `confidential`.
- `gh -R o/r pr merge 1` e `gh pr -R o/r merge 1` pedem; `gh -R o/r pr list` e `gh pr -R o/r list` passam.
- `gh gist list`, `gh secret list`, `gh run view|watch|list`, `gh search`, `gh status`, `gh auth status` e `gh <comando> --help` passam.
- `gh run rerun` passa com `github` na allowlist e pede sem ela.
- `gh auth status -t` é negado.
- Cada forma colada acima tem a mesma decisão da forma separada; `curl -fsSL`, `curl -D h.txt`, `curl -ofd.txt` e `curl -HFoo:d` seguem leitura.
- Leituras do `gh` que hoje não tornam um commit misto continuam assim.
- A suíte completa passa.
