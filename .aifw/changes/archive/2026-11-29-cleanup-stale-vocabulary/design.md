# Design — Limpar vocabulário antigo pós-ADR-0050

## Context

Sobras apontadas na revisão do ADR-0050 e numa varredura (`git grep` por waiver, break-glass, conformance eval, aifw eval, PLANNED, WORK e papéis aposentados):

- `docs/authority.md:46` admite "exceção temporária" registrada em ADR; o ADR-0047 tirou a exceção temporária.
- `policies/core.yaml:70` exige "conformance eval" passando; o `aifw eval` saiu (ADR-0047). O que existe é `aifw route eval` (evidência `routing-eval`, que fica).
- `docs/migrations.md:13` manda executar "conformance evals".
- `REQ-SUBAGENTS-REVIEW-FLOW` diz que toda revisão L2/L3 tem duas etapas; pelo ADR-0048 (`assessment.review_rule`) o adversário só roda em L2 CRITICAL, L3 SAFE e L3 CRITICAL.
- `REQ-SUBAGENTS-REVIEW-PROFILE` aplica o perfil leve a "L2 ou L3 de risco baixo ou médio" e o cenário usa PLANNED/WORK; o código (`path_context`, `tests_python/test_review_profile.py`) cita a exceção só em L3 SAFE.
- `REQ-ASSESSOR-SHADOW-METRICS` define `criticalDemoted` pelo "caminho CRITICAL" e o cenário usa "sugestão WORK"; o código conta veredito com complexidade L3 e sugestão abaixo de L3 (`assessment.report`, `test_assessment.py`).

## Approach

1. ADR-0052 e deltas (`specs/claude-subagents.delta.yaml` com 2 modified, `specs/task-assessor.delta.yaml` com 1 modified), IDs preservados.
2. Após a aprovação, o `aifw-executor` edita `docs/authority.md`, `policies/core.yaml`, `docs/migrations.md` e `CHANGELOG.md`, e roda `aifw resolve build` e `aifw map build` se algum ficar desatual.
3. Suíte, `spec validate/analyze`, revisão independente (adversário, depois QA), `validate --change`, `spec archive` (que faz o `spec sync`).

## Decisions

- A versão da regra `routing.eval-before-automation` fica 2.0.0: a mudança só corrige o nome do mecanismo, que é o mesmo (`routing-eval`).
- `waived` no schema de trace fica (non-goal).

## Risks and rollback

- Texto de requisito que afirme mais do que o código faz: cada frase conferida contra `assessment.py`, `assessment_eval.py`, a skill e os testes citados; revisão independente.
- Rollback: reverter o commit; nenhum dado ou formato muda.
