# Independent review — remove-routing-commands

## Adversário

Rodada de correção. Escopo: o diff desde a revisão anterior (`evidence/independent-review-1.md`), que reescreve o caso `brain-model` de `evals/assessment/context-cases.yaml` como `model-cascade` e acrescenta esse arquivo aos paths de TASK-DOCS em `tasks.yaml`. Conferido contra o proposal (Scope itens 3 e 8).

### Achado 1 da rodada anterior: corrigido

- O caso `brain-model` não existe mais. Nenhuma referência viva a `brain-model` fora do registro de execução em `.aifw/runs`.
- O novo caso `model-cascade` espera `docs/routing.md` e `docs/claude-code.md`. Os dois existem e a suíte os indexa. O caso também faz sentido: a tabela de modelos dos subagentes fica em `docs/claude-code.md` (`## Modelos`, linha 142), e `docs/routing.md` aponta para ela (linha 21).
- Reproduzi: `python ctxeval.py <worktree> <worktree>` (script em `C:\Users\DarkSquash\AppData\Local\Temp\claude\s\494672416067\scratchpad\ctxeval.py`, modelo stub, sem rede) dá `OK 20`. A suíte `context` volta a rodar com os 20 casos.
- `tasks.yaml` lista `evals/assessment/context-cases.yaml` (linha 56).
- A correção não quebrou nada que eu tenha encontrado. A única outra menção a BRAIN em `evals/` está em `traceability-cases.yaml:34`, no caso `swap-01`. É texto sintético com `expected: weak`, e `run_traceability` não lê arquivos do projeto.

### Ressalvas (sem prova de defeito, não reprovam)

- No índice do git, `evals/assessment/context-cases.yaml` está modificado e fora do stage (` M`). `evidence/context-eval.txt` e `evidence/independent-review-1.md` não são rastreados (`??`), e `tasks.yaml` e `evidence/tests.txt` têm alterações fora do stage (`AM`). Um commit só do que está no stage perde a correção. Cabe ao orquestrador incluir esses arquivos.
- Não reexecutei a suíte completa. Confiei em `evidence/tests.txt` (1293 passed).
- Seguem válidas as ressalvas da rodada anterior: a evidência `delegation-record` não tem produtor, `.aifw/adoption/discovery.json:84` ainda cita o runbook apagado e o `framework.lock.yaml` não foi regenerado.

## QA

Escopo: `git diff HEAD` mais `git status` (base c3e10a1), contra proposal (Scope e Acceptance), design, delta `agent-autonomy`, `tasks.yaml`, `traceability.yaml` e ADR-0058. Perfil de revisão: completo; o adversário rodou nas duas rodadas. Eixos Standards e Spec: `principle-catalogs/engineering-principles.yaml` e lista de smells aplicados ao diff, sem `CODING_STANDARDS.md` nem `CONTRIBUTING.md` no repositório.

### Critérios de aceitação

| Critério | Evidência | Resultado |
| --- | --- | --- |
| `aifw route --help` falha no argparse; referência gerada não cita `route` | Reexecutei: `MANIFEST_INVALID: ... invalid choice: 'route'`. `grep -i route docs/cli-reference.generated.md` vazio. Evidência: `evidence/removed-commands.txt` | ok |
| Grep da Acceptance só acha migrations, CHANGELOG e o teste de comandos removidos | Reexecutei: só `tests_python/test_workflows.py:101` (teste novo do `init`) e `docs/migrations.md:92,99,100`. `docs/python-migration.md:28` é histórico (Non-goals). Evidência: `evidence/acceptance-grep.txt` | ok |
| `change classify` e `change assess --diff` iguais | `routing.py` mantém `classify_change`, `derive_signals`, regex; `test_parity` (classificação e permissões) e `test_audit_features` passam; `legacy-parity.json` perdeu só a chave `routing` (conferi por JSON: `classification` e `permissions` idênticos a HEAD) | ok |
| `test_agent_autonomy` prova que `route explain` não existe | `test_agent_autonomy.py` parametriza `route explain\|status\|eval\|activate` e `assess judge`; `evidence/scenario-tests.txt` | ok |
| Suíte completa | Reexecutei: `pytest tests_python`, 1293 passed (114 s). `evidence/tests.txt` coincide | ok |
| `ruff check`, `ruff format --check` | Reexecutei: `All checks passed!`, `400 files already formatted` | ok |
| `scripts/generate_cli_reference.py --check` | Não consegui reexecutar (o hook barra o comando ao revisor). `evidence/cli-reference-check.txt` está vazio (o `--check` não imprime em sucesso); a referência não cita `route` e a paridade de comandos (`commands.json`, `cli-parity.json`) passa na suíte | ressalva |
| `aifw map check`, `resolve check`, `claude check` | Reexecutei: `current: true` (map e resolve), `status: pass` (claude) | ok |
| `spec validate` e `spec analyze` sem erro; ADR-0058 ligado | Reexecutei: `pass: true`, `findings: []` nos dois. `traceability.yaml` liga `REQ-AUTONOMY-ROUTING` governedBy `ADR-0058`; `SCN-AUTONOMY-ROUTING` verifiedBy `TEST-REMOVE-ROUTING-COMMANDS` e `EVIDENCE-SCENARIO-TESTS`, ambos existentes | ok |

### Itens do Scope

1. CLI e `OPERATIONS`: removidos em `cli.py` (diff conferido; imports sobrando já saíram, ruff limpo).
2. `routing.py`: sem `ALIASES`, `route_task`, `load_routing`, `routing_state`, `evaluate_routing_cases`; docstring ajustada.
3. Arquivos: `schemas/routing.schema.json`, `evals/routing/cases.yaml`, `.aifw/routing.yaml`, `docs/runbooks/routing-regression.md` apagados; entrada do `templates/project-scaffold.json` removida; teste novo prova que `init` não cria o arquivo.
4. Hook: só `".aifw/routing.yaml"` saiu de `CONTROL` (1 linha); `test_hooks` trocou o caso para `gates.yaml`.
5. Política: `delegation.capability-ceiling` 1.0.0, `hard`, `overridable: false`; `routing-eval` e `routing.eval-before-automation` só restam em CHANGELOG, ADRs históricos, migrations e artefatos da própria mudança. `effective-policy.json` regenerado e `resolve check` atual.
6. Spec: delta modifica `REQ-AUTONOMY-ROUTING` sem citar `route explain`.
7. Testes e fixtures: acompanhados; sem testes órfãos.
8. Texto e derivados: `docs/routing.md`, skill (template e cópia, `claude check` pass), README, HOW_TO_USE, docs, CHANGELOG, nota em `docs/migrations.md`, ADR-0058 e a referência gerada conferidos no diff. `evals/assessment/context-cases.yaml` (achado da rodada 1) corrigido, com `evidence/context-eval.txt` (`OK 20`) e listado em `tasks.yaml`.

### Standards

- Remoção pura, sem abstração nova: sem Speculative Generality, Duplicated Code ou Shotgun Surgery. Nomes novos (`delegation.capability-ceiling`, `test_init_does_not_create_the_removed_routing_table`, `model-cascade`) são honestos. O comentário da regra diz o porquê (ADR-0058). Os testes novos são comportamentais e legíveis. Nada a apontar.

### Spec

- Nenhum requisito faltando, parcial ou implementado errado, e nenhum comportamento não pedido (o diff é só o do Scope). Resíduos já aceitos e registrados no ADR: `suggestedRoute` e `change classify --complexity`.

### Ressalvas (não reprovam)

- Conhecidas, sem nova prova: evidência `delegation-record` sem produtor; `discovery.json` e `discovered.md` citando o runbook apagado; `framework.lock.yaml` inalterado com `resolve check` atual.
- `scripts/generate_cli_reference.py --check` não reexecutado por mim; evidência vazia por natureza do comando.
- Índice do git: `evals/assessment/context-cases.yaml`, `tasks.yaml` e `evidence/tests.txt` com alterações fora do stage, e `evidence/context-eval.txt`, `evidence/independent-review-1.md` e `independent-review.md` não rastreados. O commit precisa incluí-los (`git add` desses arquivos), senão perde a correção do caso `model-cascade`.

Resultado: aprovado com ressalvas
