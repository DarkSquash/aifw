# Design — Remove os catálogos de decisão e de princípios

## Context

Uso conferido no código em 2026-12-10 (base `c3e10a1`).

| Item | Quem usa | Fica? |
| --- | --- | --- |
| `catalogs.py` (`load_decision_catalogs`, `recommend_decision`, `recommend_workspace`, `approve_decision`, `load_principles`) | `cli.py` (handlers de `decision` e `principle`, import na L336), `assessment.py:574` (`suggest_signals`), `assessment_eval.py:133` (`run_decisions`), `tests_python/test_workflows.py:7,57-66` | Não. |
| `decision-catalogs/*.yaml`, `principle-catalogs/*.yaml` | só `catalogs.py`, `setup.py:13-14`, `MANIFEST.in:5-6`, skill e `aifw-qa` (texto) | Não. |
| `schemas/decision-catalog`, `principle-catalog`, `decision-record`, `decision-case` | `catalogs.py` (validação) | Não; o executor confirma por grep antes de apagar. `catalog.schema.json` é do catálogo de entidades e fica. |
| feature `decisions` (`common.FEATURES`, `assessment.py` L34, 68, 579, 615, 643, 878, 917; `assessment_eval.py:214`) | `assess eval/verdict/report`, lembretes | Sai de `FEATURES`; o enum do schema mantém o valor como ignorado. |
| `hooks.py:55` (`.aifw/decisions/`) | proteção de arquivos já aprovados | Fica (ADR-0058 item 5). |
| intake, adopt, map, resolve, gates, `install_template` | não usam catálogos (o `catalog.yaml` deles é o de entidades) | Não mudam. |

`aifw.yaml` deste repositório lista `decisions` em `spec.assessment.features`. `.aifw/catalog.yaml` tem os componentes `component:decision-engine` e `component:principle-review` apontando para `catalogs.py`.

Arquivos de controle que a mudança altera (pedem confirmação ao editar): `aifw.yaml`, `.aifw/catalog.yaml` (só pelo `aifw map build` se ele for derivado; se for fonte, editar as duas entidades), `.claude/skills/aifw-workflow/SKILL.md` e `.claude/agents/aifw-qa.md` (regenerados por `aifw claude enable --no-graphify`, nunca à mão).

## Approach

Só remoção, mais a tolerância no schema e um teste de compatibilidade. Nenhuma tarefa toca o núcleo do hook. Ordem: CLI e módulo primeiro, depois avaliador, depois conteúdo e empacotamento, skill, docs e gerados.

1. **TASK-CLI.** `cli.py`: tirar os parsers `decision` (list, recommend, approve) e `principle` (list), `decision approve` de `APPROVALS`, os handlers (L492-530) e o import de `catalogs`; manter o loop `build/check` da L166, que é de outro comando. Apagar `catalogs.py`. Ajustar `tests_python/fixtures/cli-parity.json`, `commands.json`, `legacy-parity.json`, `test_cli_parity.py`, `test_workflows.py` (sai `test_decision_approval` e o import) e `scripts/verify_wheel.py` (saem as duas linhas). Verificação: `pytest tests_python/test_cli.py tests_python/test_cli_parity.py tests_python/test_workflows.py`.
2. **TASK-ASSESSOR.** `common.FEATURES` sem `decisions`; `assessment.py` sem `suggest_signals`, `SIGNAL_CONFIDENCE` (se só ela usar), as entradas `decisions` de `LOGS`, vereditos, perguntas e o ramo da L643; `assessment_eval.py` sem `run_decisions`; apagar `evals/assessment/decisions-cases.yaml` e `tests_python/test_assessment_decisions.py`. `schemas/project-manifest.schema.json`: `decisions` fica no enum, com `description` dizendo que é ignorado (ADR-0058). Teste novo em `tests_python/test_assessment_legacy_decisions.py` para `SCN-ASSESSOR-LEGACY-DECISIONS` (manifesto com `decisions` valida e carrega, lembretes sem `decisions`, `assess eval` e `assess verdict` com `--feature decisions` recusam). `aifw.yaml` sem `decisions`. Verificação: `pytest tests_python/test_assessment*.py` e o teste novo.
3. **TASK-ASSETS.** Apagar `decision-catalogs/`, `principle-catalogs/` e os 4 schemas (depois de grep confirmar que nada mais os cita); `setup.py` e `MANIFEST.in` sem as pastas; `.aifw/catalog.yaml` sem `component:decision-engine` e `component:principle-review` e sem as relações que apontam para eles. Verificação: `pytest tests_python/test_hardening.py tests_python/test_workflows.py` e `aifw map check`.
4. **TASK-SKILL.** `templates/claude/skills/aifw-workflow/SKILL.md`: L37 sem `decision approve` na lista de aprovações humanas; apagar o bullet da L40; L60 passa a "no eixo Standards, use os padrões documentados do repositório e a lista de smells da skill". `templates/claude/agents/aifw-qa.md:16` sem `principle-catalogs/` (o resto da frase fica). Depois `aifw claude enable --no-graphify` regenera `.claude/`; conferir `aifw claude check` e `git diff --stat` só com os dois arquivos. Verificação: `pytest tests_python/test_review_profile.py tests_python/test_cascade.py tests_python/test_role_subagents.py`.
5. **TASK-DOCS.** README (comandos, árvore de pastas, links), HOW_TO_USE (tabela de skills, seções de `decision` e `principle`, texto do intake), `docs/cli.md`, `docs/architecture.md`, `docs/claude-code.md`, `docs/project-map.md` se citar; apagar `docs/decision-catalogs.md` e `docs/engineering-principles.md`; status de ADR-0005, ADR-0007 e ADR-0029 para "substituído pelo ADR-0058"; seção nova em `docs/migrations.md`; entrada no CHANGELOG. Verificação: grep de aceitação.
6. **TASK-GENERATED.** `python scripts/generate_cli_reference.py`, `aifw map build`, depois `--check`, `aifw map check`, `aifw resolve check`.

## Verification

- Suíte inteira (`pytest -q -p no:cacheprovider tests_python`), `ruff check` e `ruff format --check`.
- `python -m build` e `python scripts/verify_wheel.py`.
- Grep de aceitação (proposal.md) e `aifw --help` sem `decision` e `principle`.
- `aifw spec validate`, `spec analyze`, `spec sync --dry-run`, `aifw validate --change remove-decision-catalogs --write`.
- Revisão independente: `aifw-adversary`, depois `aifw-qa` (L2 CRITICAL).

## Rollback

Reverter os commits da mudança e rodar `aifw claude enable` para regenerar a skill e o subagente. Nenhum formato persistido muda: `.aifw/decisions/` e `.aifw/decision-cases/` nunca são apagados, e um `aifw.yaml` com `decisions` vale nos schemas antigo e novo. Os gerados voltam com o revert ou com `scripts/generate_cli_reference.py` e `aifw map build`.
