# Proposal — Liberar claude -p --chrome no hook

## Intent

Sessões abertas pelo Claude Projects não recebem o Claude in Chrome. Para delegar uma tarefa de navegador (por exemplo, gerar imagem no Google Flow pelo Brave), a sessão precisa rodar `claude -p --chrome "..."`. Hoje o hook nega todo `claude -p`/`--print` como forja de aprovação ("approvals must be run by the person approving").

## Scope

- `python/aifw/shell.py` (`forges_prompt`): `claude -p`/`--print` com `--chrome` deixa de ser forja, salvo se trouxer uma flag que reusa sessão ou desliga a governança.
- Testes em `tests_python/test_agent_autonomy.py`, delta de `agent-autonomy`, ADR-0063, CHANGELOG.

## Non-goals

- Liberar `claude -p` sem `--chrome`.
- Mudar como a aprovação é gravada (já presa à sessão que pediu, ADR-0037).

## Acceptance

- `claude -p --chrome "gera imagem"` e `claude --print --chrome ...` não são negados pela regra de aprovação.
- Continuam negados: `claude -p sim`, e `claude -p --chrome` com `-c`, `--continue`, `-r`, `--resume`, `--session-id`, `--fork-session`, `--from-pr`, `--bare`, `--safe-mode`, `--restricted`, as variáveis `CLAUDE_CODE_SIMPLE` e `CLAUDE_CODE_SAFE_MODE` no comando, `--settings`, `--setting-sources`, `--permission-mode`, `--dangerously-skip-permissions` ou `--allow-dangerously-skip-permissions` (também na forma `--flag=valor`).
- Os testes atuais do hook seguem verdes.
