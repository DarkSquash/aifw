# Independent review — remove-routing-commands

## Adversário

Escopo: `git diff --cached HEAD` (base c3e10a1; o `origin/main` andou para 382e1eb depois, por isso `docs/gap-audit-2026-08-23.md` e `docs/python-migration.md` aparecem no diff contra `origin/main` sem fazer parte desta mudança). Contra proposal (Scope e Acceptance), design, delta `agent-autonomy` e ADR-0061. Procurei quem ainda depende do que saiu: imports, assets, schema, scaffold, wheel, política, hook, gates, fixtures, suítes de eval.

Conferido e sem defeito:

- `aifw route --help` sai com erro do argparse (`invalid choice: 'route'`, exit 1). `docs/cli-reference.generated.md` não tem nenhum `route`.
- O grep da Acceptance só acha `docs/migrations.md`, `test_workflows.py:101` (teste novo do `init`) e `docs/python-migration.md:28`. Esse arquivo é histórico (Non-goals) e já saiu no `origin/main`.
- A suíte completa passa: `pytest tests_python`, 1293 passed. `map check`, `resolve check`, `claude check`, `spec validate` e `spec analyze remove-routing-commands` também passam.
- `routing.py` ficou só com `classify_change`, `derive_signals` e as regex; `assessment.py:269` e `cli.py` (`change classify`) continuam importando dele. Os testes de paridade de classificação passam.
- `hooks.CONTROL` perdeu só `.aifw/routing.yaml`. Fora de `.aifw/changes/archive` e das ADRs, nenhuma referência viva a `RoutingPolicy`, `routing-eval`, `routing.schema` ou `evals/routing`.

### Achado 1: a suíte `context` de `aifw assess eval` ainda espera o runbook apagado

- Arquivo: `evals/assessment/context-cases.yaml:13-15`, caso `brain-model` ("Trocar o modelo usado na rota BRAIN", `expected: [docs/routing.md, docs/decisions/ADR-0003-routing-disabled-default.md, docs/runbooks/routing-regression.md]`).
- Spec: o proposal, Scope item 3, apaga `docs/runbooks/routing-regression.md`, e o item 8 cobre "Texto e derivados". Esse ponto ligado à remoção ficou sem ajuste. O grep da Acceptance não pega o caso porque não olha `evals/`.
- Cenário: `aifw assess eval --feature context` no repositório. `assessment_eval.run_context` (linhas 170-176) exige que todo documento esperado esteja no índice de contexto e aborta antes da primeira chamada ao modelo.
- Evidência: rodei `run_context` sobre o worktree com um modelo stub, sem rede (script em `C:\Users\DarkSquash\AppData\Local\Temp\claude\s\494672416067\scratchpad\ctxeval.py`). Saída: `AifwError Case brain-model expects documents this project does not index. ['docs/runbooks/routing-regression.md']`. Em HEAD o runbook existe (`git show HEAD:docs/runbooks/routing-regression.md`) e é o único esperado ausente, então antes a suíte rodava. Regressão: a suíte de 20 casos inteira deixa de rodar.
- Correção sugerida: tirar o runbook do `expected` do caso `brain-model`, ou reescrever ou remover o caso. A tarefa "rota BRAIN" deixou de existir como conceito, e o caso também perde o sentido junto com as seções FAST/WORK/BRAIN de `docs/routing.md`.
- Severidade: média. Afeta só o eval da própria suíte do repositório; num projeto adotado esse caso já não casava com os documentos.

### Ressalvas (sem prova de defeito, não reprovam)

- `delegation.capability-ceiling` declara a evidência `delegation-record`, que nenhum gate produz, igual ao `routing-eval` de antes. A política resolve e o `resolve check` passa, mas a evidência continua sem produtor.
- `.aifw/adoption/discovery.json:84` ainda lista o runbook apagado. É saída de adoção, no mesmo critério de `docs/architecture/discovered.md` (Non-goals).
- Não rodei `ruff` (não há executável no PATH desta sessão) nem `scripts/generate_cli_reference.py --check` (o hook barrou o comando para o revisor). Confiei em `evidence/ruff-*.txt` e `evidence/cli-reference-check.txt`, e conferi à mão que a referência gerada não cita `route`.
- `framework.lock.yaml` não mudou, embora o proposal diga que seria regenerado. O `resolve check` dá `current: true`, então tudo indica que o lock não depende do texto da regra.

Resultado: reprovado
