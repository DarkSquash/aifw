# Design — Remover aifw context select e o avaliador de contexto

## Context

Conferido no código em 2026-12-16 (base `origin/main` 42bc80b).

| Item | Quem usa | Destino |
| --- | --- | --- |
| `context.select_context` | só `cli.py` (`context select`), `test_context`, `test_assessment_context`, `scripts/verify_wheel.py` | sai |
| `assessment.review_context`, `RELEVANT_DOC`, `doc_state`, `short`, `SUGGEST_THRESHOLD`, `DOUBT_THRESHOLD` | só `review_context` e a entrada `context` de `SHAPES` | saem |
| `context` em `LOGS`, `VALUES`, `suggestion`, `SHAPES`, `FEATURES` | relatório, vereditos e lembretes do recurso | saem |
| `context.check_context` | `gates.py` (gate `context-integrity`), `context check`; `review_context` (sai) | fica |
| `context.build_index` | `context index`, `check_context` | fica |
| `context.redact` | `hooks.py` | fica |
| `.aifw/context-index.json` (baseline) | `check_context` compara; só `context index --write` o grava | fica |

Nenhum hook, skill (fora a frase "quando a ajuda listar `context`"), subagente ou gate chama `context select`.

## Approach

1. `cli.py`: tirar o parser de `context select`, o ramo de execução (e o `review_context`).
2. `context.py`: tirar `select_context`. `assessment.py`: tirar `review_context` e o que só ele usava, e as entradas `context`; `common.FEATURES` perde `context`; `aifw.yaml` perde a feature.
3. Schema `project-manifest`: `context` fica no enum como valor ignorado (manifestos antigos validam), igual a `decisions` (ADR-0061); `assess report|verdict --feature context` é recusado pelo argparse porque `FEATURES` não o lista.
4. Testes, fixtures e `verify_wheel.py` acompanham; `REQ-CONTEXT-SELECTION` sai pelo delta.
5. Textos, ADR-0065, `docs/cli-reference.generated.md` e `PROJECT_MAP.md`/catálogo conferidos por `generate_cli_reference.py` e `aifw map check`.

## Decisions

- **`context index` fica.** Evidência: `check_context` compara o estado atual com `.aifw/context-index.json`, e o único produtor do baseline é `build_index(write=True)`, chamado só por `context index --write` (também usado por `scripts/verify_wheel.py` e citado pela skill). Sem o comando, a detecção de drift (`DOCUMENT_CHANGED`, `SOURCE_CHANGED`) e a evidência do gate ficariam inalcançáveis, e `check_context` precisaria perder o código de drift, que o pedido manda manter. Sem o `index`, `check_context` ainda funcionaria (referências), mas pela metade.
- `context` continua no enum do schema como legado ignorado: invalidar `aifw.yaml` existente seria quebra sem ganho.
- Campos `intents`/`required` do índice ficam: tirar muda o schema `context-index` e invalida baselines.

## Risks and rollback

- Script ou CI que rode `aifw context select` passa a falhar; a nota de migração diz para tirar a chamada.
- `.aifw/assessments/context*.jsonl` de projetos que ligaram o recurso ficam sem leitor.
- Rollback: reverter o commit e rodar `aifw claude enable --no-graphify`; a referência da CLI volta com o revert ou é regenerada.
