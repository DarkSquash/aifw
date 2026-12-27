# Design — Limite de cinco tentativas em impasse, revisão e recusa do Merger

## Context

O impasse é o único limite em código (`python/aifw/impasse.py`, `record_attempt`). O da revisão (ADR-0038) e o da recusa do Merger (ADR-0085) são instruções lidas pela sessão.

## Approach

1. Código: `record_attempt` compara com 5 em qualquer impacto; sai a condição por impacto.
2. Testes: `test_cuts_decisions.py` cobre a quarta e a quinta falha nos quatro níveis; `test_governance.py`, `test_structure_commands.py` e `test_hook_gaps.py` passam a registrar cinco falhas para chegar a `OPEN`; `test_role_subagents.py` e `test_project_work_rules.py` procuram "quinta".
3. Textos: `CONSTITUTION.md` §10, `docs/impasse-prevention.md`, `docs/claude-code.md`, `references/revisao.md`, `references/multica.md`, `references/intake-impasse.md` e `templates/claude/projects-instructions.md`.
4. ADR-0099, com a nota de revisão no Status dos ADR-0038, ADR-0076 e ADR-0085, e o CHANGELOG.

## Decisions

- Um número só para tudo, sem configuração: ninguém pediu ajuste por projeto.
- Custo aceito: até três tentativas a mais em L2/L3 e até duas rodadas a mais de revisão ou de Merger antes de a pessoa ser chamada, com o tempo e o uso correspondentes. Uma rodada de revisão pode esperar o `agy` por até 20 min (ADR-0097).

## Risks and rollback

- Risco: em L2/L3 o agente insiste por mais tempo em algo que a regra do framework impede. Mitigação: a estratégia repetida ainda abre o caso na hora, alterações destrutivas param na primeira falha, e evidência forte pode abrir o caso antes do teto.
- Reversão: reverter o commit. Casos já gravados não mudam de estado.
