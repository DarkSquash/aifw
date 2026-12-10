# Revisão independente — remove-assess-eval

Revisor único (L2, sem adversário): eixos Spec e Standards.

## QA

Diff conferido: `git diff HEAD` mais o ADR-0057 não rastreado (10 arquivos fora de `evals/`, 362 remoções, 9 inserções).

| Critério (proposal.md, Acceptance e Scope) | Evidência |
|---|---|
| `assess eval --help` falha com erro do argparse | Rodei `PYTHONPATH=python python -m aifw assess eval --help`: `MANIFEST_INVALID: argument subcommand: invalid choice: 'eval' (choose from 'report', 'verdict')`. Também em `evidence/cli.txt` (rc=1, esperado). |
| `assess report`, `assess verdict`, `route eval` intactos | `evidence/cli.txt`: `assess report --help` rc=0 com as mesmas opções. Rodei `route eval --json`: 32/32. O diff de `cli.py` só tira o comando `assess eval` e seu ramo; `FEATURES` e `write_json` seguem em uso (`cli.py:12,20,187,194,586`). `assessment.py` não está no diff. |
| Arquivos apagados | `git status`: `assessment_eval.py`, `test_assessment_eval.py` e as seis suítes de `evals/assessment/` saem do índice. `evals/` fica só com `reports` e `routing`. |
| Nenhuma referência viva a `assessment_eval`, `evals/assessment`, `assess eval` | `git grep -i -E "assess eval\|assessment_eval\|evals/assessment"` excluindo `.aifw/changes/archive`, `docs/decisions`, `docs/plans` e a pasta da mudança devolve só `.aifw/specs/current/task-assessor.yaml:79` e o CHANGELOG (linha 7, a entrada nova; linhas 26 e 129, histórico). Não há ocorrência em código, testes, fixtures, scripts, `.github`, `templates`, `.claude`, `pyproject`/`setup.py`/`MANIFEST.in` (só `recursive-include evals *`, genérico). As fixtures `commands.json` e `cli-parity.json` só têm `route eval`. |
| Spec aceita ainda cita o eval | `.aifw/specs/current/task-assessor.yaml:68-80` mantém o texto antigo. É esperado: o delta só vira spec aceita no `spec sync` do archive, como nas mudanças anteriores (ex.: cleanup-stale-vocabulary). Não é achado. |
| Docs, catálogo, mapa, referência gerada | `docs/cli.md` (linha do `assess eval` removida), `HOW_TO_USE.md` (comando e parágrafo removidos), `docs/routing.md:56` (sem `pathBelowExpected` nem `exactByStage` no eval, mantém `criticalDemoted`), `.aifw/catalog.yaml` e `PROJECT_MAP.md` (descrição "Casos de roteamento." e digest novo), `docs/cli-reference.generated.md` (bloco `assess eval` removido, 56 para 55 comandos; confere com o diff do parser). |
| CHANGELOG | `CHANGELOG.md:5-8`, seção "Removido" em "Não lançado", cita o ADR-0057 e diz que relatório e vereditos ficam. |
| ADR-0057 | `docs/decisions/ADR-0057-remove-assess-eval.md`: mesmo formato do ADR-0047 (status, data, impacto, change, `Amends: ADR-0033`), com Contexto, Decisão, Alternativas, Consequências e Rollback. As decisões batem com `proposal.md` e `design.md`. Os ADRs antigos ficam como histórico, conforme o Non-goals. |
| Delta `REQ-ASSESSOR-SHADOW-METRICS` | `specs/task-assessor.delta.yaml`: `modified`, MUST, o enunciado mantém `criticalDemoted` e a "complexidade L3 rebaixada" e perde o eval e o `pathBelowExpected`. O cenário perde a parte do eval. Coerente com o código: `assessment.report`/`render_report` seguem, e `tests_python/test_assessment.py` (suíte de 3019 testes verde) cobre o relatório. `traceability.yaml` liga `SCN-ASSESSOR-SHADOW-METRICS` a `evidence/tests.txt`. |
| Suíte e gates | `evidence/tests.txt`: 3019 passed. Rodei `python -m ruff check .` (All checks passed) e `ruff format --check .` (397 já formatados). |
| `aifw validate --change remove-assess-eval` verde | Não consegui confirmar: o comando passou de 120 s no meu ambiente (provavelmente roda os gates) e o hook de revisor negou `spec sync`, `map check` e `generate_cli_reference --check`. Fica como limite da verificação; o `design.md` e o `evidence/` do executor registram a execução, e o diff da referência gerada confere à mão com o parser. |

### Eixo Standards

- Só remoção, sem código novo, sem comando "deprecated" nem flag: segue o padrão do ADR-0047.
- Nenhum import órfão: `ruff check` limpo. Nenhum smell novo no diff.
- Arquivos tocados estão dentro de `paths` de `tasks.yaml` (docs, HOW_TO_USE, CHANGELOG, PROJECT_MAP, catálogo, `cli.py`, `evals/assessment/`, testes).

### Ressalvas

1. `validate --change` não reproduzido por mim (acima).
2. `.aifw/assessments/shadow.jsonl` tem 1 linha citando o termo, mas é registro local ignorado pelo git (`.gitignore:16`); não é referência viva.
3. `evidence/cli.txt` e `tests.txt` registram o comando como `aifw ...`; neste worktree o código novo só roda com `PYTHONPATH=python`. Refiz com isso e o resultado confere.

Resultado: aprovado com ressalvas
