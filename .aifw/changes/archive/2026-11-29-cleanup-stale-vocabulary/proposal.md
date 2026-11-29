# Proposal — Limpar vocabulário antigo pós-ADR-0050

## Intent

Terminar o alinhamento do ADR-0050: textos e specs aceitas que ainda descrevem a exceção temporária, o `aifw eval` ("conformance eval") e os caminhos FAST/WORK/PLANNED/CRITICAL do avaliador.

## Scope

- `docs/authority.md`: a frase "Exceção temporária não é override permanente: registre-a em ADR" sai; não há exceção temporária (ADR-0047).
- `policies/core.yaml` (`routing.eval-before-automation`): "conformance eval" vira "routing evaluation (`aifw route eval`)"; `aifw resolve build` regenera `.aifw/effective-policy.json` e `.aifw/framework.lock.yaml`.
- `docs/migrations.md` passo 7: "conformance evals" vira "avaliação de roteamento (`aifw route eval`)".
- Specs aceitas por delta: `REQ-SUBAGENTS-REVIEW-FLOW`, `REQ-SUBAGENTS-REVIEW-PROFILE` (claude-subagents) e `REQ-ASSESSOR-SHADOW-METRICS` (task-assessor) passam aos caminhos L1–L3 × FAST/SAFE/CRITICAL e à cascata do ADR-0048.
- ADR-0051 e nota no CHANGELOG.

## Non-goals

- Rotas FAST/WORK/BRAIN de `aifw route` (`docs/routing.md`, `CONSTITUTION.md`, `README.md`, `evals/routing/`): é o roteamento vigente, outro eixo.
- Status `waived` em `schemas/traceability.schema.json` e `python/aifw/specs.py`: formato persistido; tirá-lo pede decisão própria.
- `docs/plans/`, `docs/audits/`, ADRs e changes arquivadas: registro histórico.
- Nenhum código, teste, schema ou chave JSON muda.

## Acceptance

- AC1: `git grep -nE "conformance eval|Exceção temporária não é override"` fora de `docs/decisions/`, `docs/audits/`, `.aifw/changes/archive/` e `CHANGELOG.md` não acha nada.
- AC2: depois do `spec sync`, nenhuma spec aceita cita os caminhos PLANNED/WORK nem "caminho CRITICAL" como valores do avaliador; os três requisitos dizem o que `assessment.py` (`review_rule`, `LIGHT_REVIEW` só em L3 SAFE, `criticalDemoted` por complexidade L3) e `assessment_eval.py` (`pathBelowExpected`) fazem.
- AC3: `aifw resolve check` e `aifw map check` ficam atuais; a suíte `pytest` passa sem mudar teste.
- AC4: `aifw spec validate`, `spec analyze` e `validate --change` sem bloqueio.
