# Proposal — Hook sem falsos positivos de arquivo de controle

## Intent

Parar as confirmações do hook que não protegem nada: o nome de um arquivo de controle citado como dado ou leitura num comando que escreve outra coisa, e a edição de um arquivo de controle que a pessoa já aprovou no plano.

## Scope

- `python/aifw/hooks.py` (`control_target`, `dirty_control`), se preciso `python/aifw/shell.py`, testes.
- ADR-0054, docs/claude-code.md, skill (template e cópia), CHANGELOG.

## Non-goals

- Instalações, push na branch padrão, merge, impasses e aprovações humanas continuam pedindo.
- Não muda o modo de permissão do Claude Code nem as settings do usuário.

## Acceptance

- SCN-HOOK-CONTROL-FALSE-POSITIVES, SCN-HOOK-CONTROL-REAL-WRITES e SCN-HOOK-CONTROL-PLANNED passam.
- Suíte inteira, ruff e gates verdes.
