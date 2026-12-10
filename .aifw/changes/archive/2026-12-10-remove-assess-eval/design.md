# Design — Cortar aifw assess eval

## Context

`aifw assess eval --feature <recurso>` (ADR-0033) roda as suítes de `evals/assessment/` contra o Decider. Só `cli.py` importa `assessment_eval`, e só o teste dele lê `evals/assessment/`. O relatório da sombra (`assess report`) e os vereditos são outro caminho (`assessment.report`, `render_report`, `record_verdicts`) e não dependem do eval.

## Approach

Uma tarefa ao `aifw-executor`:

1. `git rm python/aifw/assessment_eval.py tests_python/test_assessment_eval.py -r evals/assessment`.
2. `cli.py`: apagar o bloco `leaf = command("assess eval", ...)` com as três opções e o `if action == "assess eval":` com o corpo. Conferir que `FEATURES` e `write_json` continuam usados.
3. Fixtures de CLI: tirar entradas de `["assess","eval"]`, se houver. Regenerar `docs/cli-reference.generated.md` com `scripts/generate_cli_reference.py`.
4. Texto: `docs/cli.md` (linha do `assess eval`), `HOW_TO_USE.md` (o comando e o parágrafo do `assess eval`), `docs/routing.md:56` (só o `criticalDemoted` do relatório), `.aifw/catalog.yaml` `resource:evals` ("Casos de roteamento."), CHANGELOG (Unreleased, "Removido"), `PROJECT_MAP.md` (regenerar com `aifw map build` se citar). ADR-0057 no formato do ADR-0047, que emenda o ADR-0033.
5. Verificação: `grep -rn "assessment_eval\|evals/assessment\|assess eval"` só no histórico; `python -m pytest -q -p no:cacheprovider`; `ruff check` e `ruff format --check`; `aifw assess eval --help` sai com 2 e `aifw assess report --help`, `aifw route eval --json` funcionam.

## Decisions

- `assess report` fica: o aviso de início de sessão e a skill o usam, e ele é a única forma de ver os ids para `assess verdict`.
- Sem comando "deprecated" nem flag: o comando some do argparse (como no ADR-0047).
- `REQ-ASSESSOR-SHADOW-METRICS` fica só com o relatório; o cenário perde a parte do eval.

## Risks and rollback

- Risco: perder a forma de medir o Decider depois de trocar o modelo. Aceito: não foi usado desde outubro; os registros `.aifw/assessments/` e o relatório continuam.
- Rollback: `git revert` do commit; nada migra dados.
