# Suíte só no CI — plano de implementação

**Goal:** tirar a suíte inteira do PC e encurtar os testes mais pesados, sem perder a cobrança do CI.

**Architecture:** o gate `tests` ausente do `.aifw/gates.yaml` passa a significar "a suíte é do CI". O hook deixa de aceitar um `aifw validate` sem esse gate como teste. Execução pela cascata do AIFW.

**Tech Stack:** Python 3.11+, pytest, pytest-xdist.

**Spec:** `proposal.md`, `design.md` e `specs/*.delta.yaml` desta pasta.

## Global Constraints

- Scaffold, profiles e projetos com o gate `tests` mantêm o comportamento atual.
- Gate `tests` presente sem comando continua bloqueando.
- Só testes ligados à mudança no PC; a suíte inteira roda no CI.
- Texto em português; nenhuma dependência nova.

## Review Focus

- `.aifw/gates.yaml` ilegível: `aifw validate` já falha; o registro da sessão não pode quebrar (o comando conta como hoje).
- `validate --change` de mudança L1/L2 em projeto sem o gate: não conta.
- Linha com pytest e `aifw validate` juntos: o pytest visível continua contando em projeto sem o gate.
- Validate em segundo plano em projeto sem o gate: não grava a própria entrada.
- Teste de `test_hook_protections` que dependa da ordem: rodar o arquivo com um processo.

### Task 1: TASK-VERIFY-GATE

**Files:** `python/aifw/hook_session.py` (`record`, `l0_change`, `record_validation`), `tests_python/test_verification.py`, `docs/claude-code.md` (linha do Stop).

**Produces:** `runs_test_gate(root, level) -> bool`: verdadeiro quando `.aifw/gates.yaml` tem o gate `tests` com `level` em `levels`, ou quando o arquivo não pode ser lido.

- [ ] Teste `test_validate_without_a_test_gate_does_not_verify`, com o gate removido do projeto: `validate --level L1` e `validate --change x` (L1) deixam `event(edited, "Stop")["reason"]` citando `app.py`, em primeiro plano e pela entrada própria; depois `run(edited, "pytest -q")`, o Stop devolve nada.
- [ ] Teste com o gate presente: o comportamento atual, já coberto por `test_validate_records_its_own_verification`, segue passando.
- [ ] Rodar o arquivo e ver o teste novo falhar; implementar; ver passar. Um pytest visível na mesma linha continua contando.
- [ ] `ruff check` e commit.

### Task 2: TASK-SHARED-REPOS

**Files:** `tests_python/test_hook_protections.py` (fixture `repo` com `scope="module"` e `tmp_path_factory`), `tests_python/test_verification.py` (fixture de módulo com `init`, `app.py` e `commit`; `edited` a copia com `shutil.copytree` e só então dispara `SessionStart`).

- [ ] Medir os dois arquivos na `main` com `-n 5` e anotar tempo e número de casos.
- [ ] Mudar as fixtures; rodar com `-n 5` e, depois, `test_hook_protections.py` com `-n 0`: mesmos casos, todos passando, até metade do tempo com `-n 5`.
- [ ] Gravar as medidas em `evidence/tests-timing.md` e commit.

### Task 3: TASK-CI-RULES

**Files:** `.aifw/gates.yaml`; `templates/claude/agents/aifw-{qa,executor,quick}.md`; `templates/claude/skills/aifw-workflow/references/{revisao,mudancas}.md`; `tests_python/test_cascade_new_roles.py`; `docs/quality-gates.md`; `docs/decisions/ADR-0106-suite-only-in-ci.md`; `CHANGELOG.md`.

- [ ] Testes de texto: `aifw-qa` e `mudancas.md` contêm "sem o gate `tests`" e "CI obrigatório do PR"; `revisao.md` contém "da rodada 2 em diante" com `aifw-adversary` e `aifw-qa` na mesma mensagem; o gate `tests` não está no `.aifw/gates.yaml` do repositório.
- [ ] Ver falhar, mudar os textos e o gate, ver passar.
- [ ] ADR-0106 emenda o ADR-0104 e o ADR-0073, com a medição da PRAC-77; status desses dois anotado. CHANGELOG com "Atenção ao atualizar": nada muda em projetos com o gate.
- [ ] Buscar com Grep textos em vigor que digam que a suíte roda no `validate` ou que o QA só roda depois do adversário, e corrigir.
- [ ] `aifw map build` e `aifw map check`; `ruff check`; commit.

### Fechamento

- [ ] `aifw-security` e `aifw-adversary` em paralelo, depois `aifw-qa`; correções pela regra nova.
- [ ] `spec status --set ready`, `aifw validate --change suite-only-in-ci --write`, `spec archive`, PR com PRAC-78, issue ao Merger.
- [ ] Conferir no CI do PR que os dois jobs rodaram a suíte inteira.
