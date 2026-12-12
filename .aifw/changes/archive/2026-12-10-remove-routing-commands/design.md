# Design — Remover os comandos de roteamento FAST/WORK/BRAIN

## Context

Conferido no código em 2026-12-10 (base `origin/main` c3e10a1).

| Item | Quem usa | Destino |
| --- | --- | --- |
| `routing.route_task`, `ALIASES` | só `cli.py` (`route explain`), `evaluate_routing_cases`, `test_parity`, `test_open_items` | sai |
| `routing.load_routing`, `routing_state` | só `cli.py` (`route explain/status`), `test_workflows`, `test_open_items` | sai |
| `routing.evaluate_routing_cases` | só `cli.py` (`route eval`), `test_workflows`, `scripts/verify_wheel.py` | sai |
| `routing.classify_change`, `derive_signals`, `changed_files`, regex `AUTH_PATH`/`DEPLOY_PATH`/`CONTROL_PATH` | `assessment.diff_floor`, `cli.py` (`change classify`), `test_audit_features`, `test_parity` | fica em `routing.py` (mover só renomearia o import sem ganho) |
| `cli.OPERATIONS` | só o parser do `route explain` | sai |
| `.aifw/routing.yaml`, `schemas/routing.schema.json` | só `load_routing`; `hooks.CONTROL` protege o caminho | saem; o caminho sai de `CONTROL` |
| `evals/routing/cases.yaml` | só `route eval` | sai (`setup.py`/`MANIFEST.in` incluem `evals` por glob, nada a mudar) |
| `policies/core.yaml` `routing.eval-before-automation` | resolução de política; evidência `routing-eval`, que nenhum gate produz | reescrita como `delegation.capability-ceiling` |
| `REQ-AUTONOMY-ROUTING` | spec aceita, cenário cita `aifw route explain` | modificada pelo delta |
| skill `aifw-workflow` | "sem ela, use `change classify` e `route explain`" | vira "sem ela, use `change classify`" |

Uso real: nenhuma chamada a `aifw route` no hook, na skill (fora a menção acima), nos subagentes, nos templates ou nos gates. ADR-0008 (Pi/Codex) cita o roteamento, mas não há adaptador Pi no código vivo. O avaliador grava `path` (ex. `L2-SAFE`), nunca a classe FAST/WORK/BRAIN da tabela.

Arquivos de controle que a mudança edita (pedem confirmação): `.aifw/routing.yaml` (apagado), `policies/core.yaml`, `.aifw/effective-policy.json` e `.aifw/framework.lock.yaml` (regenerados por `aifw resolve build`), `.claude/skills/aifw-workflow/SKILL.md` (regenerado por `aifw claude enable --no-graphify`).

## Approach

Só remoção, na ordem que mantém o hook vivo importável:

1. **TASK-HOOK-CORE (sessão principal):** em `python/aifw/hooks.py`, tirar `".aifw/routing.yaml",` de `CONTROL`. Editar cópia, `py_compile`, copiar, `python -c "import aifw.hooks"`.
2. **TASK-CLI-ROUTING (executor):** `cli.py` sem os três comandos, o bloco de execução e `OPERATIONS`; `routing.py` sem `ALIASES`, `route_task`, `load_routing`, `routing_state`, `evaluate_routing_cases` (e imports que sobrarem sem uso); apagar `schemas/routing.schema.json`, `evals/routing/`, `.aifw/routing.yaml`; tirar a entrada do `templates/project-scaffold.json`; `scripts/verify_wheel.py` sem a linha do `route eval`; testes: `test_cli` fica só com a parte de `change classify`, `test_workflows` e `test_open_items` perdem os testes de roteamento, `test_parity` perde o caso `routing` e `legacy-parity.json` a chave `routing`, `test_hooks` troca o caso `routing.yaml` por `.aifw\gates.yaml`, `test_agent_autonomy` acrescenta `route explain` e `route eval` aos comandos removidos, `commands.json` e `cli-parity.json` perdem as entradas `route`. Um teste novo: `init` não cria `.aifw/routing.yaml`.
3. **TASK-POLICY (executor):** `policies/core.yaml`: `routing.eval-before-automation` vira `delegation.capability-ceiling` (versão 1.0.0, mesma severidade `hard`, `overridable: false`, statement "Delegated agents never exceed the parent's capabilities.", evidência `delegation-record`); `aifw resolve build`; conferir com grep que nenhum profile ou teste cita o id antigo.
4. **TASK-DOCS (executor):** os textos da lista do proposal, a nota em `docs/migrations.md` e no CHANGELOG, a skill (template) e `aifw claude enable --no-graphify`, `scripts/generate_cli_reference.py`, `aifw map build`.

## Decisions

- `classify_change` e `derive_signals` ficam em `routing.py`: mover para `assessment.py` criaria import circular com `cli.py` e não reduz código.
- `suggestedRoute` fica na saída de `classify_change`: é JSON público do `change classify` e da paridade; tirá-lo é outra mudança.
- A regra de política é reescrita, não apagada: o teto de capacidade dos subagentes (`childAgents.capabilityCeiling: parent`) continua real.
- Sem shim: `aifw route` some do argparse, como no ADR-0047.

## Risks and rollback

- Projeto adotado com `.aifw/routing.yaml` antigo: o arquivo fica inerte e deixa de ser protegido pelo hook. Risco aceito, nada o lê.
- Script ou CI externo que rode `aifw route eval` passa a falhar; a nota de migração diz para tirar a chamada.
- Rollback: reverter os commits e rodar `aifw claude enable --no-graphify` e `aifw resolve build`. Nenhum formato persistido muda de forma incompatível.
