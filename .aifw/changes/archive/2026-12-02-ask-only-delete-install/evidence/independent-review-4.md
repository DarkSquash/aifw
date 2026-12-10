# Revisão independente — ask-only-delete-install (QA, rodada 4)

## QA

Nova rodada de QA depois da correção do delta. A revisão anterior está em `evidence/independent-review-3.md`. O código não mudou desde ela; conferi isso e refiz o que cabia.

### Verificação da correção do delta

- `specs/claude-hook.delta.yaml` agora tem `added` com `REQ-HOOK-ASK-DELETE-INSTALL` e `REQ-HOOK-REPLY-WHILE-WAITING`, `modified` com `REQ-HOOK-CONTROL-WRITES` e `removed` com `REQ-HOOK-CONTROL-PLANNED` (com `reason`). A `traceability.yaml` ganhou `REQ-HOOK-CONTROL-WRITES` governedBy ADR-0056 e os dois cenários reescritos verifiedBy `TEST-ASK-DELETE-INSTALL`.
- `aifw spec analyze ask-only-delete-install --json`: `pass: true`, sem achados; requisitos 4 de 4 ligados a tarefa, cenários 7 de 7 verificados, tarefas 3 de 3.
- `aifw spec sync ask-only-delete-install --dry-run --json`: `claude-hook` em `update`, `added` os dois requisitos novos, `modified` `REQ-HOOK-CONTROL-WRITES`, `removed` `REQ-HOOK-CONTROL-PLANNED`. A spec resultante fica com `REQ-HOOK-ASK-DELETE-INSTALL` (4 cenários), `REQ-HOOK-CONTROL-WRITES` (2), `REQ-HOOK-GIT-EXEC`, `GIT-LISTING`, `REPLY-WHILE-WAITING`, `SCRIPT-FILES`, `TASK-RUNNERS` e `UNREADABLE-CODE`; `REQ-HOOK-CONTROL-PLANNED` sai.
- Exemplos dos cenários reescritos, avaliados com `aifw.hooks.evaluate` num projeto criado por `init` (`scratchpad/qa-cases2.json` com `scratchpad/adv/probe.py`):
  - FALSE-POSITIVES: `cat > probe.py` com heredoc que cita `.aifw/runs/x`, `git checkout -b x && grep approval.md docs` e `git add .claude/settings.json && git commit -m x` dão `None`. Os três batem.
  - REAL-WRITES: `cat > .aifw/runs/x <<EOF` e `echo x >> .claude/settings.json` dão `deny` com o motivo "é editado pela pessoa, não pelo agente"; `sed -i s/a/b/ aifw.yaml` e `echo x >> policies/core.yaml` dão `None`. Os quatro batem.
  - Acréscimo meu: `cd docs && cp x ../aifw.yaml`, `git diff -- aifw.yaml > x.diff` e `cat a > aifw.yaml` dão `None`, coerente com a regra nova.
- Testes: `test_hooks.py:327` (`SCN-HOOK-CONTROL-FALSE-POSITIVES`, 13 comandos) e, para o REAL-WRITES, `test_real_writes_to_the_fixed_core_deny` (16 comandos) e `test_other_control_files_no_longer_ask`. Nenhum teste cita o id `SCN-HOOK-CONTROL-REAL-WRITES` no docstring (os de núcleo fixo citam `SCN-HOOK-HARD-CORE-DENY`); a cobertura existe, só falta o rótulo.

### Critérios de aceitação e gates

- Os 5 cenários da proposta passam (provas da rodada anterior mantidas; ver `evidence/independent-review-3.md`).
- Suíte inteira rodada por mim agora: `3006 passed in 125.32s`. `ruff check python tests_python`: tudo certo. `ruff format --check`: 62 arquivos já formatados.
- Documentação e skill (template e cópia idênticos, sha256 `9c2ed661...` confere): sem mudança desde a rodada anterior e sem divergência.

### Outras specs aceitas

Procurei em todas as specs de `.aifw/specs/current/` o que o novo contrato desmente.

**Contradição provada, bloqueia o archive**

- `claude-subagents.yaml`, `REQ-SUBAGENTS-DEFINITIONS-CONTROL` (MUST): "Editar as definições `.claude/agents/aifw-*.md` deve pedir confirmação, como a skill do AIFW". O cenário diz: "A edição pede confirmação; o `aifw claude enable` roda sem perguntar". Provei na árvore atual: `Edit` em `.claude/agents/aifw-qa.md` dá `None`, e `sed -i s/a/b/ .claude/agents/aifw-qa.md` dá `None`. Nenhum pede, porque as definições dos subagentes e a skill deixaram de ser controle (ADR-0056, item 1). Nenhum teste cita `SCN-SUBAGENTS-DEFINITIONS-CONTROL`. É a mesma classe do defeito da rodada anterior: o delta não toca esse requisito, então o archive deixaria na spec corrente um MUST que o código desmente.
- Correção mínima: acrescentar ao mesmo delta (ou a um `claude-subagents.delta.yaml`) `REQ-SUBAGENTS-DEFINITIONS-CONTROL` em `modified`, com o enunciado "editar as definições `.claude/agents/aifw-*.md` não pede confirmação (ADR-0056) e o `aifw claude enable` continua instalando-as sem perguntar" e o cenário reescrito, ou em `removed` com `reason`. Depois, `traceability.yaml` com o vínculo e `spec analyze` e `spec sync --dry-run` de novo. Se o delta ganhar a capability `claude-subagents`, a `tasks.yaml` precisa cobri-la também.

**Ressalvas (texto desatualizado, sem prova de comportamento errado)**

- `agent-autonomy.yaml`, `REQ-AUTONOMY-CHAT-APPROVAL`, segundo `then`: "Enquanto o pedido espera, o hook nega qualquer ferramenta daquela sessão". Agora `mcp__hearthbot__*`, `AskUserQuestion` e `mcp__claude-code-remote__send_message` passam (já descrito no novo `REQ-HOOK-REPLY-WHILE-WAITING`). As duas specs convivem, mas a mais antiga fica literalmente imprecisa. Vale um `modified` com "qualquer ferramenta, salvo as que só falam com a pessoa".
- `agent-autonomy.yaml`, `REQ-AUTONOMY-APPROVED-SCOPE`: o enunciado já diz "com `changeScope` ask" e continua verdadeiro; o `given` do cenário não diz que o projeto opta por `ask`, mas o teste (`test_approved_scope.py:16`) faz a opção explícita. Vale deixar o `given` explícito.
- Verifiquei e não contradizem: `REQ-AUTONOMY-EXTERNAL-WRITES` (escrita fora da allowlist ainda pede; leitura não é citada), `REQ-AUTONOMY-PUBLISH`, `REQ-AUTONOMY-SECRETS`, `REQ-AUTONOMY-BRANCH-PUSH`, `REQ-SUBAGENTS-MANDATORY-ORCHESTRATION`, `REQ-SUBAGENTS-REVIEWER-GUARD` e as de `aifw-control-plane.yaml` e `task-assessor.yaml`. As demais de `claude-hook.yaml` (`GIT-EXEC`, `GIT-LISTING`, `SCRIPT-FILES`, `TASK-RUNNERS`, `UNREADABLE-CODE`) são sobre git e código ilegível e os testes seguem passando.

### Eixo Standards

Sem mudança desde a rodada anterior: nenhum padrão documentado violado. Continuam dois juízos sem bloqueio (`AIFW_FILE` e `AIFW_TEXT` duplicam a ideia de "arquivo do AIFW"; o nome `deletion()` ficou enganoso).

### Pendências antes do archive

1. Resolver `REQ-SUBAGENTS-DEFINITIONS-CONTROL` no delta (bloqueio acima).
2. Registrar as rodadas 3 e 4 em `evidence/tests.txt` (3006 passed; ruff limpo).
3. Recomendado: `modified` para `REQ-AUTONOMY-CHAT-APPROVAL` e clarear o `given` de `SCN-AUTONOMY-APPROVED-SCOPE`.

Resultado: reprovado
