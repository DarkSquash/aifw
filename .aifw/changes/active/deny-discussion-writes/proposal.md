# Proposal — Escrita externa proibida vale para PR e comentário

## Intent

Com `externalServices.writes: denied` e `remoteMutation: branches`, o hook libera `gh pr create`, `gh pr comment`, `gh issue comment` e as chamadas equivalentes por `gh api` e `curl`. Reproduzido na main em `240393e`. A exceção de discussão de PR em `item_findings` vem antes da regra de `denied`. O ADR-0077 registra isso como limite conhecido, mas o requisito REQ-AUTONOMY-WRITES-DENIED e `docs/security.md` dizem que toda escrita externa é negada (PRAC-33).

## Scope

- Com `denied`, abrir, editar, comentar, revisar ou fechar PR e issue no GitHub é negado com `policy-denies-external-write`, por `gh`, `gh api` ou `curl`.
- Leituras (`gh pr view`) seguem livres.

## Non-goals

- `writes: human-approval` e `writes: allowlist` ficam como estão: PR e comentário seguem `remoteMutation`.
- `git push` para branch de trabalho segue `remoteMutation`; merge de PR e publicação continuam pedindo confirmação.
- `gh gist create` e `gh secret set`, hoje lidos como leitura, ficam para outra issue.

## Acceptance

- Com `denied` e `branches`, os cinco comandos (`gh pr create`, `gh pr comment`, `gh issue comment`, `gh api .../comments -f`, `curl -X POST .../comments`) são negados.
- Com `denied` e `branches`, `gh pr view` passa.
- Com `allowlist` e `human-approval`, os cinco continuam passando sob `branches`.
- A suíte completa passa.
