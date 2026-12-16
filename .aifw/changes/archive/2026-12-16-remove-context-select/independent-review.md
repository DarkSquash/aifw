# Revisão independente: remove-context-select

## QA

Revisor único (L2 FAST): eixos Standards e Spec feitos aqui. Base `origin/main`; comandos com `PYTHONPATH=<worktree>/python`.

### Critérios de aceitação (proposal.md)

| Critério | Evidência | Resultado |
| --- | --- | --- |
| `aifw context select` falha com erro de argparse; a referência da CLI não o cita | Rodei `python -m aifw context select --task x`: `MANIFEST_INVALID: argument subcommand: invalid choice: 'select' (choose from 'index', 'check')`, rc=1. `docs/cli-reference.generated.md` perdeu a seção (contagem 45 para 44). `tests_python/test_agent_autonomy.py` ganhou o caso `["context","select","--task","login"]` em `test_removed_commands_are_gone`. | ok |
| grep de aceitação só acha o teste de comando removido, `docs/migrations.md` e o CHANGELOG | Rodei o grep do proposal: só `docs/migrations.md` (linhas 132-138). O teste usa lista de argumentos, então não casa o texto; o CHANGELOG fica fora do glob do grep, mas tem a nota nova (linha 11) e uma entrada histórica antiga (linha 167), as duas permitidas. Sem sobra de `select_context`, `review_context`, `RELEVANT_DOC`, `doc_state`, `SUGGEST_THRESHOLD`, `DOUBT_THRESHOLD` em python, tests_python, templates, schemas, scripts, README, HOW_TO_USE e docs (fora de ADR, plans, archive). | ok |
| `context index` e `context check` e o gate `context-integrity` seguem iguais | `python -m aifw context check --json` funciona. `context.py` só perdeu `select_context`; `build_index`, `check_context` e `redact` intactos (diff). Os testes de `test_context.py` restantes cobrem referências, drift, vazamento e o gate. | ok |
| Suíte completa, `ruff check`, `ruff format --check`, `generate_cli_reference --check`, `map check`, `resolve check` | Rodei a suíte completa: saiu com código 0 e 100% de pontos, sem falhas (`evidence/tests.txt`: 1286 passed). `ruff check --no-cache`: All checks passed. `ruff format --check --no-cache`: 439 files already formatted. `aifw map check` e `aifw resolve check`: `current: true`. `generate_cli_reference.py --check`: o hook bloqueou o script para o revisor, então não rodei; confio em `evidence/cli-reference-check.txt` (vazio, rc registrado só pela ausência de saída) e no diff do arquivo gerado, que bate com `--feature {tasks,impasse,intake,traceability}`. | ok, com uma verificação só por evidência do executor |
| `spec validate` e `analyze` sem erro; ADR-0065 ligado em `traceability.yaml` | `aifw spec validate remove-context-select` e `spec analyze remove-context-select`: `pass: true`, `findings: []`. `traceability.yaml` liga `REQ-CONTEXT-SELECTION` a design, ADR-0065 e TASK-CODE. O delta remove o requisito com motivo. | ok |

### Escopo (proposal, itens 1 a 6)

- Item 1 e 2: `cli.py` sem parser nem ramo de `select` (o `else` agora é `check_context`); `context.py` sem `select_context`; `assessment.py` sem `review_context`, `RELEVANT_DOC`, `doc_state`, `short`, os dois limiares e as entradas `context` de `LOGS`, `VALUES`, `SHAPES` e `suggestion`; `common.FEATURES` e `aifw.yaml` sem `context`. Ruff limpo, então não sobraram imports mortos.
- Item 3: schema mantém `context` no enum, descrição atualizada. `test_manifest_listing_context_validates_and_the_feature_is_gone` prova que o manifesto valida, que `FEATURES` e `LOGS` não têm `context`, que `record_verdicts` e o argparse recusam `--feature context` e que nenhum lembrete pendente cita `context`. Confirmei `assess report --feature context` recusado.
- Item 4: `test_assessment_context.py` removido; casos de `select` em `test_context.py` removidos ou trocados por `context check`; `verify_wheel.py` sem a chamada.
- Item 5: delta `context-intelligence.delta.yaml` remove `REQ-CONTEXT-SELECTION`. O requisito continua em `.aifw/specs/current/context-intelligence.yaml` até o archive aplicar o delta; é o fluxo esperado, não falha.
- Item 6: docs, README, HOW_TO_USE, skill (template), migrations, CHANGELOG, ADR-0065 e referência da CLI atualizados. A decisão de manter `context index` está em design.md (Decisions) e no ADR-0065 com a evidência de que `--write` é o único produtor do baseline; é coerente com `check_context` e com `verify_wheel.py`.
- Sem comportamento fora do pedido: o diff só remove e ajusta textos e testes.

### Standards

Padrão do repositório respeitado: ADR novo no formato dos anteriores (Amends, Rollback), nota de migração, CHANGELOG em "Removido", sem reescrever ADRs, plans ou archive, cópias `.claude/` não versionadas. Sem smell novo no diff.

### Ressalvas (não bloqueiam)

1. Resíduo de valores mortos em `python/aifw/cli.py` (linhas 177-178): `assess verdict --value` ainda aceita `model` e `keyword`, que só existiam para `context`. `record_verdicts` recusa o valor para as outras features, então não há erro funcional, mas a ajuda e `docs/cli-reference.generated.md` ainda listam `model,keyword`. O proposal não os cita; vale limpar junto (e regenerar a referência) ou registrar como resíduo no ADR.
2. Título e catálogo desatualizados: `docs/context-intelligence.md` ainda abre com "Contexto por tarefa e consistência das instruções", e `.aifw/catalog.yaml` (linha 17, "Contexto por tarefa") e `PROJECT_MAP.md` mantêm esse tópico. README e HOW_TO_USE passaram a chamar o link de "inventário e consistência", então o texto do link e o título do alvo divergem. Também sobrou "o título principal serve como resumo pesquisável" no mesmo doc, e `intents` segue documentado como metadado, embora nada mais o use (o ADR-0065 já registra `intents`/`required` como resíduo).
3. `generate_cli_reference.py --check` não foi reexecutado por mim (bloqueado pelo hook do revisor); o resultado vem da evidência do executor e do diff coerente do arquivo gerado.

Resultado: aprovado com ressalvas
