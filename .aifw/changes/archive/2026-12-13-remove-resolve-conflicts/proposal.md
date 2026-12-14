# Proposal — Remover o resolvedor de conflitos do GitHub

## Intent

Remove o workflow resolve-conflicts.yml e a capability github-claude-action; a resolução de conflitos passou para um agente externo na Multica (ADR-0064).

## Scope

Apagar `.github/workflows/resolve-conflicts.yml`, aposentar a capability `github-claude-action` e registrar o ADR-0064.

## Non-goals

Não mexer em `ci.yml`.


## Acceptance

O workflow não existe mais e `.aifw/specs/current/github-claude-action.yaml` some no archive.
