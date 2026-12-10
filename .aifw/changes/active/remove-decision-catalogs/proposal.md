# Proposal — Remove os catálogos de decisão e de princípios

## Intent

Remove os comandos decision e principle list, catalogs.py, decision-catalogs/, principle-catalogs/ e a avaliação decisions do Decider, sem uso real, mantendo legível o aifw.yaml que ainda lista a feature decisions. Card PRA-7 do Linear. Decisão em [ADR-0057](../../../../docs/decisions/ADR-0057-remove-decision-catalogs.md).

## Scope

- CLI: `decision list/recommend/approve` e `principle list`.
- Código: `catalogs.py`, `suggest_signals` e o resto da avaliação `decisions` em `assessment.py`, `run_decisions` em `assessment_eval.py`, `decisions` em `FEATURES`.
- Conteúdo e empacotamento: `decision-catalogs/`, `principle-catalogs/`, 4 schemas, `evals/assessment/decisions-cases.yaml`, `setup.py`, `MANIFEST.in`, `scripts/verify_wheel.py`.
- Skill `aifw-workflow` e subagente `aifw-qa` (templates e cópias regeneradas).
- Documentação, CHANGELOG, nota de migração e artefatos gerados.

## Non-goals

- O núcleo do hook (`hooks.py`, `shell.py`, `indirect.py`): `.aifw/decisions/` continua protegido.
- Arquivos já gravados em projetos (`.aifw/decisions/`, `.aifw/decision-cases/`, `.aifw/assessments/decisions.jsonl`).
- Planos antigos em `docs/plans/` e os retratos gerados pela adoção.

## Acceptance

- `aifw decision` e `aifw principle` não existem mais na CLI (`aifw --help`).
- Nenhuma referência a `catalogs`, `decision-catalogs`, `principle-catalogs`, `decision recommend/list/approve`, `principle list` ou `suggest-signals` fora de ADRs, `docs/plans/`, CHANGELOG, `docs/migrations.md`, retratos de adoção e `.aifw/changes/archive/`.
- `SCN-ASSESSOR-LEGACY-DECISIONS` passa: um `aifw.yaml` com `decisions` valida e carrega, e `assess eval/verdict --feature decisions` recusam.
- Suíte completa, ruff, `generate_cli_reference.py --check`, `map check`, `resolve check`, `claude check`, build e `verify_wheel.py` verdes.
