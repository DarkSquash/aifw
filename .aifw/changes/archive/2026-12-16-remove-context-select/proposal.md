# Proposal — Remover aifw context select e o avaliador de contexto

## Intent

Remove `aifw context select`, `select_context`, `review_context` e o recurso `context` do modo sombra, mantendo `context index`, `context check`, `check_context` e `redact` (card PRAC-4).

Nem a skill, nem os hooks, nem os subagentes chamam `context select`; `.aifw/assessments/context.jsonl` nunca foi gravado neste repositório; o graphify cobre a busca de documentação. Só remoção.

## Scope

1. CLI: parser e despacho de `context select` em `cli.py`; `select_context` em `context.py`.
2. `assessment.py`: `review_context`, `RELEVANT_DOC`, `doc_state`, `short`, `SUGGEST_THRESHOLD`, `DOUBT_THRESHOLD` e as entradas `context` de `LOGS`, `VALUES`, `SHAPES` e `suggestion`; `context` sai de `FEATURES` (`common.py`) e de `aifw.yaml`.
3. Schema do manifesto: `context` fica no enum como valor legado ignorado (descrição atualizada), como `decisions`.
4. Testes: `test_assessment_context.py` sai; os casos de `select` de `test_context.py` saem ou passam a usar `context check`; `test_agent_autonomy` prova que `context select` não existe; `test_assessment_legacy_decisions` prova que `context` legado valida e é recusado em `assess --feature`. `scripts/verify_wheel.py` perde a chamada de `select`.
5. Spec aceita: `REQ-CONTEXT-SELECTION` sai de `context-intelligence`.
6. Texto: `docs/context-intelligence.md`, `docs/routing.md`, HOW_TO_USE, README, skill (template), `docs/migrations.md`, CHANGELOG, ADR-0065 e `docs/cli-reference.generated.md` regenerado.

## Non-goals

- `context index`, `context check`, `build_index`, `check_context`, `redact` e o gate `context-integrity` não mudam.
- Campos `intents` e `required` do índice e o schema `context-index` não mudam (baselines salvos continuam válidos).
- ADRs, `docs/plans/`, entradas antigas do CHANGELOG e `.aifw/changes/archive/` não se reescrevem. As cópias `.claude/` são geradas e não versionadas.

## Acceptance

- `aifw context select` falha com erro de argparse; `docs/cli-reference.generated.md` não o cita.
- `grep -rn -E "select_context|review_context|context select|context-verdicts" python scripts schemas templates policies tests_python README.md HOW_TO_USE.md docs/*.md` só acha o teste de comando removido, `docs/migrations.md` e o CHANGELOG.
- `aifw context index|check` e o gate `context-integrity` seguem iguais (suíte `test_context`).
- Suíte completa, `ruff check`, `ruff format --check`, `generate_cli_reference.py --check`, `aifw map check`, `aifw resolve check` passam.
- `aifw spec validate` e `analyze` sem erro; ADR-0065 ligado em `traceability.yaml`.
