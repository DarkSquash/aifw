# Revisão independente — ask-only-delete-install (QA, rodada 5)

## QA

Nova rodada de QA depois dos deltas de `claude-subagents` e `agent-autonomy`. A revisão anterior está em `evidence/independent-review-4.md`. O código não mudou (`git diff HEAD --stat -- python`: os mesmos 2 arquivos, 144 inserções e 115 remoções); refiz os gates e conferi todas as specs aceitas contra o código e contra a spec resultante.

### Gates

- Suíte inteira: `3006 passed in 180.41s`. `ruff check python tests_python`: tudo certo. `ruff format --check python tests_python`: 62 arquivos já formatados.
- `aifw spec analyze ask-only-delete-install --json`: `pass: true`, sem achados; requisitos 7 de 7 ligados a tarefa, cenários 10 de 10 verificados, tarefas 3 de 3.
- `aifw spec sync ask-only-delete-install --dry-run --json`: `pass: true`; três capabilities em `update`:
  - `agent-autonomy`: `modified` `REQ-AUTONOMY-APPROVED-SCOPE` e `REQ-AUTONOMY-CHAT-APPROVAL`.
  - `claude-hook`: `added` `REQ-HOOK-ASK-DELETE-INSTALL` e `REQ-HOOK-REPLY-WHILE-WAITING`, `modified` `REQ-HOOK-CONTROL-WRITES`, `removed` `REQ-HOOK-CONTROL-PLANNED`.
  - `claude-subagents`: `modified` `REQ-SUBAGENTS-DEFINITIONS-CONTROL`.
- A `traceability.yaml` liga os requisitos novos e modificados à ADR-0056 e os cenários ao `TEST-ASK-DELETE-INSTALL`.

### Os deltas novos contra o código

Provei com `aifw.hooks.evaluate` num projeto criado por `init` (`scratchpad/qa-cases3.json`, `qa-probe4.py`):

- `REQ-SUBAGENTS-DEFINITIONS-CONTROL` (reescrito): `Edit` em `.claude/agents/aifw-qa.md` dá `None`; `sed -i s/a/b/ .claude/agents/aifw-qa.md` dá `None`; `rm .claude/agents/aifw-qa.md` dá `ask` ("deletes the AIFW file"). O enunciado novo bate. O `aifw claude enable` sem pergunta não repeti; a coordenação o provou e a instalação não passa pelo hook de comandos.
- `REQ-AUTONOMY-APPROVED-SCOPE` (reescrito): o `given` agora diz `changeScope ask`, e o teste (`test_approved_scope.py:16`) faz a opção explícita; o padrão `allow` está coberto pelos testes de `changeScope`. Bate.
- `REQ-AUTONOMY-CHAT-APPROVAL` (reescrito): as três ferramentas de resposta passam durante a espera e o `approval.md`/`change.yaml` são núcleo fixo negado (provado nos cenários HARD-CORE-DENY e REPLY-WHILE-WAITING). Bate.

### Todas as specs aceitas contra o código

Conferi cada requisito de `claude-hook`, `agent-autonomy`, `claude-subagents`, `aifw-control-plane`, `task-assessor`, `claude-graphify` e `context-intelligence` contra o que a mudança alterou.

**Contradição provada, bloqueia o archive**

- `claude-hook.yaml`, `REQ-HOOK-GIT-EXEC` (MUST): "O hook deve pedir confirmação para configurações do git que executam programas e para edições em .git/hooks e .git/config". O cenário: "edita .git/hooks ou .git/config ... O hook pede confirmação". Provei na árvore atual: `Edit` em `.git/hooks/pre-commit` e em `.git/config` dão `deny` (motivo "é editado pela pessoa, não pelo agente"), assim como `sed -i s/a/b/ .git/config` e `echo x > .git/hooks/pre-commit`. Em origin/main os dois eram `ask`. Os testes foram atualizados de propósito (`test_indirect_code.py`: `ask` virou `deny`), e a ADR-0056 diz que `.git/` é núcleo fixo e é negado; só a spec aceita não acompanhou. A parte de `git config alias...` e `core.hooksPath` continua igual a origin/main (a ação é `opaque`, e o projeto de teste tem `opaqueCode: allow`, igual no `main`).
- Correção mínima: no `claude-hook.delta.yaml`, `REQ-HOOK-GIT-EXEC` em `modified` com o enunciado "pedir confirmação para configurações do git que executam programas; edições em `.git/` (hooks e config) são negadas sem perguntar, por serem núcleo fixo (ADR-0056)" e o cenário reescrito (`then`: a edição de `.git/hooks` e `.git/config` é negada; a configuração que executa programa pede; a leitura segue livre). Depois, vínculos na `traceability.yaml` (`governedBy` ADR-0056, `verifiedBy` `TEST-ASK-DELETE-INSTALL` para `SCN-HOOK-GIT-EXEC`), e rodar `spec analyze` e `spec sync --dry-run` de novo.

**Sem contradição**

- `claude-hook`: `GIT-LISTING`, `SCRIPT-FILES`, `TASK-RUNNERS` e `UNREADABLE-CODE` tratam de classificação de comandos e de código que o hook não lê; nada disso mudou.
- `agent-autonomy`: `BRANCH-PUSH` (`git push origin main` continua pedindo), `EXTERNAL-WRITES` (escrita fora da allowlist ainda pede; leitura externa não aparece no texto), `PUBLISH`, `SECRETS`, `LEGACY-BREAKGLASS` e `ROUTING` continuam verdadeiros.
- `claude-subagents`: `MANDATORY-ORCHESTRATION` e `REVIEWER-GUARD` continuam verdadeiros (a regra do revisor não depende dos arquivos de controle); `CASCADE`, `DELEGATION`, `EDITED-BACKUP`, `INSTALL`, `REVIEW-FLOW` e `REVIEW-PROFILE` tratam do `aifw claude enable`, da cascata e da skill, não do que o hook pede.
- `aifw-control-plane`, `task-assessor`, `claude-graphify` e `context-intelligence`: não tocam arquivos de controle nem confirmações do hook. `claude-graphify` ("o hook não ganha regra para o graphify") continua verdadeiro.

### Critérios, documentação e Standards

- Os 5 cenários da proposta continuam provados (`evidence/independent-review-3.md` e `-4.md`), e os dois cenários reescritos de `REQ-HOOK-CONTROL-WRITES` batem.
- Documentação e skill: sem mudança desde a revisão anterior; template e cópia idênticos e sha256 `9c2ed661...` confere. A ADR-0056 e `docs/claude-code.md` já descrevem `.git/` negado.
- Standards: sem violação dura. Os dois juízos de antes continuam (`AIFW_FILE`/`AIFW_TEXT`; o nome `deletion()`). Novo, menor: o teste `test_git_hooks_and_config_are_are_denied` tem "are" repetido no nome.

### Pendências antes do archive

1. Resolver `REQ-HOOK-GIT-EXEC` no delta de `claude-hook` (bloqueio acima).
2. Registrar as rodadas 3 a 5 em `evidence/tests.txt` (3006 passed; ruff limpo).

Resultado: reprovado
