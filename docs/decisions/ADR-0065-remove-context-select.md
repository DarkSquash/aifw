# ADR-0065: Remover `aifw context select` e o avaliador de contexto

- Status: accepted
- Date: 2026-12-16
- Impact: L2
- Change: `remove-context-select`
- Amends: ADR-0012 (seleção de contexto por tarefa) e ADR-0026 (avaliação `context` do modo sombra)

## Contexto

`aifw context select` escolhe documentos por palavras em comum entre a tarefa e o caminho ou o `scope` de cada documento, e fecha as dependências declaradas. Nem a skill (que só o citava como "quando a ajuda listar `context`"), nem os hooks, nem os subagentes o chamam. Com `context` em `spec.assessment.features`, o `review_context` pergunta ao Decider se cada documento é relevante e grava o resultado em `.aifw/assessments/context.jsonl`; esse arquivo nunca foi gravado neste repositório. A busca por conteúdo do projeto é coberta pelo graphify.

`context check` (e o gate `context-integrity`, em `gates.py`) usa `build_index` e `check_context`, que não dependem de `select_context`.

## Decisão

1. Remover `aifw context select`, `context.select_context`, `assessment.review_context` e o que só eles usavam em `assessment.py` (`RELEVANT_DOC`, `doc_state`, `short`, `SUGGEST_THRESHOLD`, `DOUBT_THRESHOLD`, as entradas `context` de `LOGS`, `VALUES`, `SHAPES` e `suggestion`), mais `context` em `FEATURES` e na lista de `aifw.yaml`.
2. Manter `aifw context index` e `aifw context check`, `build_index`, `check_context` e `redact` (usado pelo hook). Evidência para manter `index`: `check_context` só detecta drift contra o baseline `.aifw/context-index.json`, e o único gerador do baseline é `context index --write` (também usado por `scripts/verify_wheel.py` e pela skill). Sem o comando, a comparação com o snapshot, a evidência do gate e `DOCUMENT_CHANGED`/`SOURCE_CHANGED` ficariam inalcançáveis.
3. `context` continua aceito no enum de `spec.assessment.features` do `project-manifest.schema.json`, ignorado, como `decisions` (ADR-0061): manifestos antigos seguem válidos. `assess report|verdict --feature context` passa a ser recusado pelo argparse.
4. `REQ-CONTEXT-SELECTION` sai da capability `context-intelligence`. Os metadados `intents`, `required` e `depends-on` do frontmatter continuam lidos e gravados no índice (schema inalterado): ainda alimentam `check`.

## Alternativas descartadas

- Cortar também `context index`: deixaria o drift do `check_context` sem produtor do baseline.
- Tirar `context` do enum do schema: invalidaria `aifw.yaml` de projetos que ligaram o recurso.
- Apagar os campos `intents` e `required` do índice: muda o schema `context-index` e invalida baselines salvos, sem ganho.

## Consequências

- Script ou CI que rode `aifw context select` falha com erro de argparse; a nota em `docs/migrations.md` diz para remover a chamada.
- `.aifw/assessments/context.jsonl` e `context-verdicts.jsonl`, se existirem, ficam sem leitor.
- Resíduo: `intents`, `required` e as estimativas de tokens do índice só existiam para a seleção; ficam no índice por compatibilidade com baselines salvos.

## Rollback

Reverter o commit e rodar `aifw claude enable --no-graphify`. `docs/cli-reference.generated.md` volta com o revert ou é regenerado com `scripts/generate_cli_reference.py`.
