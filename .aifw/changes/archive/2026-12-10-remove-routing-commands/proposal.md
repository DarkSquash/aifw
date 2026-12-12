# Proposal — Remover os comandos de roteamento FAST/WORK/BRAIN

## Intent

Remove aifw route explain, status e eval, a tabela .aifw/routing.yaml, o schema e a suite evals/routing, mantendo classify_change e derive_signals, que o avaliador de tarefas usa.

No Claude Code quem escolhe o modelo é o avaliador de tarefas (cascata do ADR-0048) com os subagentes por papel. A tabela FAST/WORK/BRAIN (haiku/sonnet/opus) virou uma segunda classificação que ninguém consulta: nem o hook, nem a skill (só uma menção "sem ela, use `route explain`"), nem os templates chamam `aifw route`. Só remoção.

## Scope

1. CLI: `aifw route explain|status|eval` e a lista `OPERATIONS`, que só o `route explain` usa.
2. `python/aifw/routing.py`: saem `ALIASES`, `route_task`, `load_routing`, `routing_state` e `evaluate_routing_cases`. Ficam `classify_change`, `derive_signals`, `changed_files` e as regex de caminho (o `assessment.py` e o `change classify` usam).
3. Arquivos: `schemas/routing.schema.json`, `evals/routing/`, `.aifw/routing.yaml` do repositório, a entrada `.aifw/routing.yaml` do `templates/project-scaffold.json`, `docs/runbooks/routing-regression.md`.
4. Hook: `.aifw/routing.yaml` sai de `CONTROL` (nada mais lê o arquivo; mesmo critério do ADR-0047).
5. Política: a regra `routing.eval-before-automation` de `policies/core.yaml` exigia `aifw route eval`. Vira `delegation.capability-ceiling`, só com a metade que continua valendo ("agentes delegados nunca passam das capacidades do pai"), e `.aifw/effective-policy.json` / `framework.lock.yaml` são regenerados por `aifw resolve build`.
6. Spec aceita: `REQ-AUTONOMY-ROUTING` (agent-autonomy) deixa de citar `aifw route explain`; passa a dizer que a classe vem do avaliador e que `aifw route` não existe.
7. Testes e fixtures: os de `route_task`, `routing_state`, `load_routing`, `route eval` e `route explain` saem; `commands.json`, `cli-parity.json`, a chave `routing` de `legacy-parity.json` e a linha do `scripts/verify_wheel.py` acompanham.
8. Texto e derivados: `docs/routing.md` (perde as seções FAST/WORK/BRAIN e Ativação, vira "Roteamento por complexidade e risco"), skill `aifw-workflow` (template e cópia regenerada), README, HOW_TO_USE, `docs/cli.md`, `docs/claude-code.md`, `docs/agent-conformance.md`, `docs/architecture.md`, `docs/tooling-and-mcps.md`, `docs/migrations.md` (nota), CHANGELOG, ADR-0062, `docs/cli-reference.generated.md` e `PROJECT_MAP.md` regenerados.

## Non-goals

- `classify_change` continua devolvendo `suggestedRoute` (FAST/WORK/BRAIN) e `change classify --complexity`: é contrato JSON público do `change classify` e das fixtures de paridade. Fica registrado como resíduo no ADR.
- Histórico: ADRs (inclusive ADR-0003, ADR-0008 e ADR-0032), `docs/audits/`, `docs/plans/`, `docs/python-migration.md`, entradas antigas do CHANGELOG e `.aifw/changes/archive/` não se reescrevem. `docs/architecture/discovered.md` é saída de adoção e não se edita à mão.
- Migração que apague `.aifw/routing.yaml` de projetos adotados: o arquivo fica inerte; a nota diz como apagar.
- `CONSTITUTION.md` e `.aifw/charter.yaml` ("model routing possuem travas executáveis"): a trava continua existindo no avaliador e no hook (ADR-0053); editar é L3 / reabre o Charter.

## Acceptance

- `aifw route --help` falha com erro de argparse; `docs/cli-reference.generated.md` não cita `route`.
- `grep -rn -E "route_task|routing_state|load_routing|evaluate_routing_cases|routing\.yaml|routing\.schema|evals/routing|aifw route|route (explain|status|eval)" python scripts schemas templates policies profiles tests_python README.md HOW_TO_USE.md docs/*.md .claude` só acha a lista de comandos removidos em `docs/migrations.md`/CHANGELOG e o teste de comandos removidos.
- `change classify` e `change assess --diff` continuam iguais (testes de `classify_change`, `derive_signals` e paridade de classificação passam).
- `test_agent_autonomy` prova que `aifw route explain` não existe.
- Suíte completa, `ruff check`, `ruff format --check`, `scripts/generate_cli_reference.py --check`, `aifw map check`, `aifw resolve check`, `aifw claude check` passam.
- `aifw spec validate` e `spec analyze` sem erro; ADR-0062 ligado em `traceability.yaml`.
