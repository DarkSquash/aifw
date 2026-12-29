# Regras do core seguem a política de permissões — Implementation Plan

**Goal:** Constitution, `core.yaml` e hook dizem o mesmo sobre efeitos externos, sem os defeitos achados no PR 103.

**Architecture:** texto do core reconhece a política de permissões como autorização permanente, com limite; no hook, a detecção de SQL destrutivo volta a valer para qualquer comando, menos citação.

**Tech Stack:** Python 3.11, pytest, YAML, Markdown.

**Spec:** `proposal.md`, `design.md`, `threat-model.md` e `migration.md` desta pasta.

## Global Constraints

- Texto da Constitution §9 e do `core.yaml` exatamente como na proposta.
- Nenhum `deny` da `main` vira livre em política nenhuma, salvo citação (ADR-0108).
- Testes com `uv run --no-sync python -m pytest`; a suíte inteira é do CI.
- No máximo 2 executores por vez.

## Review Focus

- `bq query 'DROP TABLE x'` com `destructiveChanges` `denied` e `human-approval`: negado.
- `grep "DROP TABLE" x.sql`, `git commit -m "drop table a"`: rodam.
- `git commit -F .env && git push`: negado; `cp .env.example .env`: roda.
- `pytest > src/app.py` com impasse aberto: negado; `pytest 2>&1 | tail`: roda.
- `permissions.yaml` antigo, com `opaqueCode`: válido.

### Task 1: Defeitos do hook

**Files:** `python/aifw/shell.py`, `python/aifw/hooks.py`; testes em `tests_python/test_no_prompts.py`.

- [ ] Testes que falham para cada exemplo do item 4 da proposta, com a política padrão e com `destructiveChanges: denied`.
- [ ] Implementar; testes passam.
- [ ] Um teste compara as decisões por política: nos casos da tabela, `denied` nunca dá decisão mais livre que `human-approval`.

### Task 2: Core e textos

**Files:** `CONSTITUTION.md`, `policies/core.yaml`, `.aifw/permissions.yaml`, `docs/decisions/ADR-0111-permission-policy-as-standing-approval.md`, `docs/migrations.md`, `docs/authority.md`, `docs/claude-code.md`, `README.md`, `CHANGELOG.md`, deltas em `specs/`, `traceability.yaml`.

- [ ] Aplicar os textos da proposta; ADR-0111 com motivação, alternativas, riscos e reversão; nota no `Status:` do ADR-0108.
- [ ] Deltas: `modified` em REQ-HOOK-DATABASE-DELETE e REQ-HOOK-SECRET-LEAVES com os casos novos.
- [ ] `aifw spec validate`, `spec analyze` e `map check` passam.

### Task 3: Comparação, revisão e PR

- [ ] `scripts/compare_hook.py --extra` e a comparação por política com a `main`; resumo em `evidence/compare-main.md`.
- [ ] `aifw-security` e `aifw-adversary` em paralelo, depois `aifw-qa`, `aifw validate --write` e archive.
- [ ] Push no PR 103, corpo atualizado (`metadata.level: L3`), issue PRAC-81 com a pessoa, que faz o merge.

**Rollback:** reverter o PR.
