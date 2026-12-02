# Design — Haiku no L1 SAFE e Sonnet direto no L2 FAST e L2 SAFE

## Context

A cascata do ADR-0048 está em `assessment.py` (`plan_rule`, `execute_rule`, `review_rule`) e o piso da delegação do ADR-0053 em `hooks.required_rank`, que repete a regra de `execute_rule`. A skill, os subagentes e a documentação descrevem a mesma tabela.

## Approach

1. `assessment.plan_rule(complexity, level)`: sem planejamento em L1 e em L2 fora de CRITICAL; o resto como hoje. `path_rule` passa o nível.
2. `assessment.execute_rule`: `aifw-quick` só em L1 FAST e L1 SAFE; L3 CRITICAL com `model: opus`; o resto `aifw-executor`.
3. `assessment.review_rule`: testes e gates em L1 e em L2 FAST; `aifw-qa` sozinho em L2 SAFE e L3 FAST; adversário e QA no resto.
4. `hooks.required_rank`: 1 em L1 FAST e L1 SAFE; 3 em L3 CRITICAL; 2 no resto. Mudança de uma linha, longe do código de permissões que outra branch altera.
5. Templates do `aifw-quick` e do `aifw-executor` (e as cópias em `.claude/` regeradas por `aifw claude enable`, com o hash), a skill (tabela e bullets de L1/L2), `docs/routing.md`, `docs/claude-code.md`, README e CHANGELOG.
6. Testes: `test_cascade.py`, `test_delegation_verdict.py`, `test_role_subagents.py`, `test_review_profile.py` e o que mais citar a cascata antiga.

## Decisions

- Sem planejador no L2 SAFE: o próprio `aifw-executor` planeja a execução, como em L1; nada de recriar o `aifw-planner` (ADR-0048).
- L2 FAST sem revisor: o risco baixo fica só com testes e gates, como L1.
- Subir continua permitido: `aifw-executor` em L1 SAFE passa no hook.

## Risks and rollback

- L1 SAFE (risco médio) fica com Haiku e sem revisor: só testes e gates seguram erro. Aceito pela pessoa.
- L2 FAST executa com modelo maior que L2 SAFE não; as duas viram iguais na execução.
- Conflito com a branch do hook de permissões em `hooks.py`: diff de uma linha em função separada.
- Rollback: reverter o commit e rodar `aifw claude enable`.
