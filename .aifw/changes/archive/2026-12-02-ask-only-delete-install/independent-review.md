# Revisão independente — ask-only-delete-install (QA, rodada 6)

## QA

Última rodada de QA, depois de `REQ-HOOK-GIT-EXEC` entrar em `modified`. A revisão anterior está em `evidence/independent-review-5.md`. Como as rodadas 3 a 5 já provaram o resto (cenários, documentação, skill, specs dos outros deltas), aqui conferi o requisito novo, os gates e uma nova varredura nas specs aceitas.

### REQ-HOOK-GIT-EXEC

- O delta (`specs/claude-hook.delta.yaml`) traz o requisito em `modified`: "pedir confirmação para configurações do git que executam programas, e negar sem perguntar edições em .git/hooks e .git/config, que são núcleo fixo (ADR-0055)", com o cenário `SCN-HOOK-GIT-EXEC` reescrito. `tasks.yaml` (TASK-CODE) lista o requisito, e a `traceability.yaml` tem `REQ-HOOK-GIT-EXEC` governedBy ADR-0055 e `SCN-HOOK-GIT-EXEC` verifiedBy `TEST-ASK-DELETE-INSTALL`.
- Provei com `aifw.hooks.evaluate` num projeto criado por `init` (`scratchpad/qa-probe5.py`):
  - `Edit` e `Write` em `.git/hooks/pre-commit` e em `.git/config`, e `echo push > .git/hooks/post-commit` dão `deny`, com o motivo "é editado pela pessoa, não pelo agente".
  - `git config alias.x '!rm -rf /'` e `git config core.hooksPath hooks` dão `ask` ("runs code the hook cannot read") com `opaqueCode: ask`.
  - `git config --get alias.x` e `git config user.name x` dão `None` (a leitura segue livre).
- Os testes que cobrem isso estão em `tests_python/test_indirect_code.py` (`test_git_hooks_and_config_are_are_denied`, `test_git_folder_is_denied_in_any_case`, `test_git_settings_that_run_programs_are_opaque`). Rodei `test_hooks.py`, `test_indirect_code.py` e `test_approved_scope.py`: `370 passed`.

### Gates

- `aifw spec analyze ask-only-delete-install --json`: `pass: true`, sem achados; requisitos 8 de 8 ligados a tarefa, cenários 11 de 11 verificados, tarefas 3 de 3.
- `aifw spec sync ask-only-delete-install --dry-run --json`: `pass: true`; `agent-autonomy` modifica `REQ-AUTONOMY-APPROVED-SCOPE` e `REQ-AUTONOMY-CHAT-APPROVAL`; `claude-hook` acrescenta `REQ-HOOK-ASK-DELETE-INSTALL` e `REQ-HOOK-REPLY-WHILE-WAITING`, modifica `REQ-HOOK-CONTROL-WRITES` e `REQ-HOOK-GIT-EXEC`, remove `REQ-HOOK-CONTROL-PLANNED`; `claude-subagents` modifica `REQ-SUBAGENTS-DEFINITIONS-CONTROL`. A spec resultante de `REQ-HOOK-GIT-EXEC` tem o enunciado e o cenário novos.
- Suíte inteira da rodada 5, com o código sem mudança: `3006 passed`. Hoje reexecutei os três arquivos de teste que tocam o requisito (370 passed) e `ruff check python tests_python` (tudo certo). Não reexecutei a suíte inteira nesta rodada, porque só os arquivos de spec mudaram desde a rodada 5.

### Última varredura nas specs aceitas

Procurei em todas as specs de `.aifw/specs/current/` por `.git/`, `.husky`, `.venv`, `node_modules`, `protectedPaths`, commit e arquivo de controle. Todas as ocorrências que o código desmentia estão agora nos requisitos que o delta modifica ou remove (`REQ-HOOK-CONTROL-PLANNED`, `REQ-HOOK-CONTROL-WRITES`, `REQ-HOOK-GIT-EXEC`). Os demais resultados são do archive (`aifw-control-plane`, "commit" de troca de estado) e do guarda de revisor (`claude-subagents`, `git commit` negado ao revisor), que a mudança não toca. Não achei outra contradição.

### Critérios, documentação e Standards

- Os 5 cenários da proposta continuam provados (`evidence/independent-review-3.md` a `-5.md`). Documentação e skill sem mudança desde então (template e cópia idênticos, sha256 `9c2ed661...` confere); a ADR-0055 e `docs/claude-code.md` já descrevem `.git/` negado.
- Standards: sem violação dura. Juízos que ficam: `AIFW_FILE` e `AIFW_TEXT` duplicam a ideia de "arquivo do AIFW"; o nome `deletion()` ficou enganoso; o nome do teste `test_git_hooks_and_config_are_are_denied` tem "are" repetido.

### Ressalvas (sem bloqueio)

- `evidence/tests.txt` para na rodada 2 de correção. Registre a rodada final (3006 passed, ruff limpo, `spec analyze` e `spec sync --dry-run` ok) antes do archive; é registro, não defeito.
- `SCN-HOOK-GIT-EXEC` diz que a configuração que executa programa "pede confirmação", e isso só vale com `opaqueCode: ask`; com `opaqueCode: allow` (padrão do `init` e deste repositório) ela roda. O texto veio de antes da mudança e o comportamento é igual ao de origin/main, então não é regressão; vale mencionar o `opaqueCode` num futuro ajuste.
- As ressalvas de segurança do adversário (`find ! -name`, `git -C .aifw rm`, `node -e` com `fs.rmSync`, entre outras) cabem no modelo de ameaça e não são regressão contra origin/main.

Resultado: aprovado com ressalvas
