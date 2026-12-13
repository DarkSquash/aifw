# ADR-0063: Remover o resolvedor de conflitos do GitHub Actions

- Status: accepted
- Date: 2026-12-13
- Impact: L1
- Change: `remove-resolve-conflicts`
- Supersedes: ADR-0059

## Contexto

Card PRA-15. O ADR-0059 criou `.github/workflows/resolve-conflicts.yml`, que resolvia conflitos de PR com a `anthropics/claude-code-action`. A resolução de conflitos passou para um agente externo na Multica, então o workflow, a capability `github-claude-action` e o que existia só para eles perdem o uso.

## Decisão

1. Apagar `.github/workflows/resolve-conflicts.yml`.
2. Remover `REQ-GHCLAUDE-CONFLICT` e `REQ-GHCLAUDE-SAFE`; o archive aposenta a capability `github-claude-action`.
3. O ADR-0059 fica como histórico, marcado como substituído.

## Alternativas descartadas

- Manter o workflow desligado: deixa código e spec sem uso.

## Consequências

- O secret `ANTHROPIC_API_KEY` e o app do Claude no GitHub deixam de ser usados pelo repositório; a pessoa pode revogá-los à mão.
- O CI (`ci.yml`) não muda.

## Rollback

Reverter o commit da mudança.
