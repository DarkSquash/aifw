# Revisão independente — trim-overlapping-commands (rodada 2)

## Adversário

### Escopo revisado

Só as correções dos dois achados da rodada 1 (`evidence/independent-review-1.md`): `git diff -- docs/cli.md HOW_TO_USE.md docs/migrations.md`, `docs/decisions/ADR-0058-trim-overlapping-commands.md` (novo) e `tasks.yaml`, contra `proposal.md` (Scope e Acceptance).

### Achados da rodada 1

1. ORPHAN_REQUIREMENT para `REQ-CONTEXT-INSTRUCTIONS`: corrigido. `tasks.yaml` liga o requisito a `TASK-CODE`. `PYTHONPATH=python python -m aifw spec analyze trim-overlapping-commands --json` com o código do worktree sai 0, sem finding `ORPHAN`.
2. Docs com `audit` como comando: corrigido.
   - `docs/cli.md`: a linha da tabela saiu; a garantia virou "comandos `check` e `adopt analyze` sem `--write` não escrevem".
   - `HOW_TO_USE.md`: os dois blocos PowerShell trocam `aifw audit --json` por `aifw map check` + `aifw adopt analyze --json`; o passo 1 virou "doctor e map check"; a seção `### aifw audit` saiu.
   - `docs/migrations.md`: o passo 8 da v0.2.0 troca `aifw audit` por `aifw map check`, e há uma nota nova de migração.
   - Com o código do worktree, `aifw map check` existe e `adopt analyze` aceita `--json`. `aifw audit` sai 1 com `invalid choice`.

### Conferências da correção

- A frase nova (migrations.md:33, ADR-0058 Consequências) diz que, sem o gate embutido, `hard` vira `not-run` e bloqueia, e `audit` vira só aviso. Ela bate com `python/aifw/gates.py:127-135`, onde um gate sem builtin e sem `command` fica `not-run` com a enforcement declarada, e com `gates.py:102-111`, onde `hard`/`human` diferente de pass bloqueia e `audit` diferente de pass só avisa. Isso atende ao Acceptance (proposal.md:30, "sem passar em silêncio"): o caso `audit` gera warning, não pass.
- Grep por `aifw audit`, `audit --json`, `instructions build/check`, `instructions-integrity` e `aifw instructions` em `*.md` fora de `.aifw/changes/`: sobram só o CHANGELOG, `docs/migrations.md`, o ADR-0058 e ADRs históricos (0014, 0045). As outras ocorrências de `audit` (`docs/quality-gates.md:8`, ADR-0033, `gap-audit`) são o nível de enforcement, não o comando. Templates, skills, `README.md`, `PROJECT_MAP.md`, scripts e testes não têm nada. Isso atende a proposal.md:32.

### Ressalvas (sem reprovação)

- O `aifw` do PATH (`~/.local/bin/aifw`) é a versão instalada antiga e ainda aceita `audit` (sai 0). As verificações desta mudança precisam rodar com `PYTHONPATH=python python -m aifw`. Isso não é defeito do diff.
- `HOW_TO_USE.md` roda `aifw adopt analyze --json` logo antes de `aifw adopt analyze --write`. É redundante, mas não está errado.

## QA

Revisor único em etapa de QA (eixos de conferência e Standards, sem subagentes). Código lido: `git diff HEAD` completo do worktree mais o ADR-0058 e a pasta da mudança.

### Critérios de aceitação (proposal.md:27-32)

1. `aifw audit` e `aifw instructions` fora do `--help`; `doctor`, `validate` e `claude projects` seguem.
   - Evidência: `PYTHONPATH=python python -m aifw --help` lista `{init,intake,map,adopt,spec,decision,principle,resolve,change,assess,route,secrets,template,runs,claude,impasse,context,doctor,validate}`, sem `audit` nem `instructions`. `claude projects` imprime "Este projeto usa o AIFW." e `doctor` devolve `healthy: true`. `validate` roda nos gates do próprio pytest e em `run_gate_set`. Código removido em `python/aifw/cli.py` (command, laço e blocos de `execute`). Atendido.
2. `gates.yaml` antigo com `instructions-integrity` não passa em silêncio.
   - Evidência (sonda própria, `run_gate_set` com `QualityGateSet` em memória): `hard` retorna `status: not-run` (bloqueia em `evaluate_quality_gates`, gates.py:102-111) e `audit` retorna `not-run` (vira warning). Bate com `docs/migrations.md` item 3 e ADR-0058 Consequências. Atendido. Não há teste dedicado a esse caso; o comportamento é o `not-run` genérico já coberto por `test_missing_hard_gate_never_passes` e `test_unproven_hard_gate_blocks` (`tests_python/test_context.py`).
3. `pytest`, `ruff check`, `ruff format --check`, `generate_cli_reference.py --check`, `map check`, `resolve check`.
   - `pytest -q`: 3018 passed em 161 s, re-executado por mim (`evidence/tests.txt` também mostra 3018 passed). `ruff check`: All checks passed. `map check` e `resolve check`: saem com JSON de digest atual. Referência da CLI: o hook do revisor bloqueou rodar `generate_cli_reference.py --check` e `ruff format --check`; a primeira, reproduzida por mim importando `render()` e comparando com `docs/cli-reference.generated.md`: igual (True). `ruff format --check` não foi rodado por mim (bloqueado pelo hook); a exigência aparece no `evidence/` do agente principal só de forma indireta. `evidence/cli-reference-check.txt` está vazio porque o `--check` não imprime nada ao passar (generate_cli_reference.py:38-41), ok.
4. Grep fora de ADRs, CHANGELOG, migrações e histórico.
   - Meu grep por `project-instructions|instructions-integrity|sync_instructions|aifw instructions|aifw audit|agent-instructions|REQ-CONTEXT-INSTRUCTIONS|aifw:instructions` sobra em: a própria pasta da mudança, `.aifw/changes/archive/*`, `.aifw/runs/*.jsonl` (log), `.aifw/specs/current/context-intelligence.yaml` (o requisito sai no archive, via delta), CHANGELOG, `docs/migrations.md`, ADR-0014, ADR-0045, ADR-0058 e `evals/assessment/traceability-cases.yaml` (dado estático de eval, já notado na rodada 1, sem efeito em código). Nenhum código, template, skill, README ou script. Atendido.

### Escopo e plano (design.md, tasks.yaml)

- Abordagem 1 a 8 entregue: cli.py, gates.py (só `context-integrity`; `instructions-integrity` removido), `instructions.py` e `templates/context/project-instructions.md` apagados, testes/fixture/`verify_wheel.py` ajustados, skill template e cópia `.claude/` sem o parágrafo (corpo igual; a cópia só difere do template pelo rodapé `aifw-version`/`aifw-sha256`, como no install), docs, catálogo sem `component:agent-instructions`, `PROJECT_MAP.md` regenerado (digest novo, linhas da entidade e da relação removidas), ADR-0058.
- Delta `specs/context-intelligence.delta.yaml` remove `REQ-CONTEXT-INSTRUCTIONS`; `tasks.yaml` liga a `TASK-CODE`; `spec analyze trim-overlapping-commands --json` retorna `pass: true`, `findings: []`.
- Nenhum comportamento além do pedido: o diff só remove, mais a reescrita do laço de builtins em `gates.py` (equivalente para `context-integrity`; o texto do `summary` perdeu "/instructions", coerente).
- Não-metas respeitadas: `doctor`, `validate`, `claude projects` e `discovery.py` intactos.

### Documentação

- README, HOW_TO_USE, `docs/cli.md`, `docs/existing-project-adoption.md`, `docs/flutter-mobile.md`, `docs/context-intelligence.md` (seção de instruções e gate removidos, texto do gate no singular), `docs/migrations.md` (nota nova + passo 8 da v0.2.0), CHANGELOG (seção "Removido") e ADR-0058 (Contexto, Decisão, Alternativas, Consequências, Rollback) coerentes entre si e com o código.
- `docs/cli-reference.generated.md` regenerado e igual à saída de `render()`.

### Eixo Standards

- `principle-catalogs/engineering-principles.yaml` e os padrões do repositório: mudança é só deleção de superfície sem uso (YAGNI), sem abstração nova, sem acoplamento novo; o laço de builtins fica mais simples (um `if` em vez de laço sobre duas ids). Nenhuma violação dura. Estilo do código (ruff check) limpo.
- Smells (juízo, sem peso de violação): `docs/migrations.md` item 3 e ADR-0058 repetem a instrução "remova o gate" duas vezes na mesma frase; redundância de redação, sem efeito.

### Ressalvas (sem reprovação)

- Falta teste que prenda o comportamento do gate legado `instructions-integrity` (not-run / bloqueio com `hard`, aviso com `audit`). Ele depende do `not-run` genérico, que tem cobertura, e foi confirmado por sonda; sugerido apenas como reforço.
- `ruff format --check` não foi reproduzido por mim (hook do revisor bloqueou); confiar na execução do agente principal.
- Redundância de redação em `docs/migrations.md` item 3 / ADR-0058 e `aifw adopt analyze --json` seguido de `--write` em `HOW_TO_USE.md` (já registrada pelo adversário).

Resultado: aprovado com ressalvas
