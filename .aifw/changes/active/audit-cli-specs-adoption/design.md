# Design — Bugs da CLI, specs, adoção e contexto (auditoria geral, etapa 2)

## Context

A etapa 1 (ADR-0074) deixou de fora os bugs que não passam pelo hook. Todos os que entram aqui foram reproduzidos na auditoria e conferidos de novo no código da `main` em 2026-12-19 (`1a4b0e5`): as linhas citadas continuam iguais.

O avaliador classificou a tarefa como L3 CRITICAL (complexidade L3, risco L2). Impacto da mudança: L2.

## Approach

Correção mínima em cada ponto, sem comando novo e sem mover módulo. Uma tarefa por área, em sequência, porque `cli.py`, `common.py` e `gates.py` aparecem em mais de uma.

1. **Raiz e saída (TASK-CLI-ROOT).** `find_root` sai de `hooks.py` para `common.py`; `hooks.py` importa de lá. `cli.main` passa `find_root(cwd)` para `execute`. Comandos que rodam sem projeto (`init`, `doctor`, `template list`, `claude install`, `claude projects`, `secrets scan` e `change classify` sem `--diff`) recebem o cwd; os outros, sem raiz, levantam `NOT_READY` com "rode `aifw init`". `init` recusa quando `find_root` do diretório pai acha um `aifw.yaml`. Os pontos de bloqueio de `specs.py` (`update_status`, `archive_change`, `assert_current_validation`) passam a usar o código `BLOCKED`; aprovação ausente e impasse congelado mantêm `APPROVAL_REQUIRED` e `IMPASSE_OPEN`. `main` devolve 2 para os três códigos e 1 para o resto. "Mudança não encontrada" continua `NOT_READY`. A mensagem do `confirm_human` no Windows acrescenta "use o PowerShell ou o Windows Terminal".
2. **Specs, gates e YAML (TASK-SPECS-GATES).** `validate_change` ganha `EMPTY_CAPABILITY_DELTA` e soma aos contadores de id os requisitos e cenários de `.aifw/specs/current/`, menos os que o próprio delta modifica ou remove. `has_content` procura a seção só em títulos `##` ou mais fundos e termina no próximo título de nível igual ou menor. `run_command` troca `subprocess.run` por `Popen` + `communicate(timeout)`; no timeout mata a árvore (`taskkill /T /F` no Windows; `start_new_session` + `killpg` no POSIX). `evaluate_quality_gates` não acrescenta o segundo `human-approval`; a revisão ausente vira resultado `not-run` com "independent-review.md ausente". `write_yaml` usa um `CoreDumper` com a união dos resolvedores implícitos do `SafeDumper` e do `CoreLoader`, para não mudar as aspas dos arquivos já versionados.
3. **Impasse e segredos (TASK-IMPASSE-SECRETS).** `record_attempt` trata `success` antes do teste de repetição; caso `RESOLVED` recusa com `NOT_READY`. `scan` lê os arquivos por linha, sem limite de tamanho, e acrescenta os arquivos de `.aifw/changes/`; `scan_history` levanta `NOT_READY` quando o `git log` falha.
4. **Adoção, intake e init (TASK-ADOPTION).** `lastVerifiedAt` sai do que entra no digest. `assess_adoption` roda `discover_project` e compara com o relatório salvo: diferente, `stale` com adicionados e removidos. A descoberta ignora `docs/architecture/discovered.md`, que o próprio `apply` gera. `apply_mapping` só acrescenta candidatos novos, pula id `manual`, lista descobertas com fonte ausente e mantém a aprovação quando nada novo entrou. `project_files` vai para `discovery.py` e passa a ser a listagem de `discover_project` e do índice de contexto. Um Component por pasta; ids repetidos levantam erro com os caminhos. Manifest ilegível entra em `unknowns`. `intake set` usa o valor cru nos campos de texto. `init` tira os três READMEs de enfeite da lista de conflito e não os cria quando existem; `ignore_local_logs` roda antes de gravar e levanta `AifwError` que nomeia o `.gitignore`.
5. **Contexto (TASK-CONTEXT).** Link só é checado por ficar dentro da raiz e existir; `safe_path` continua valendo para o que é lido. Todo achado leva `target`. Trecho em crase sai antes da busca de links. Front matter sem fechamento vira corpo. `fingerprint` normaliza o fim de linha. O resumo do gate traz a contagem por código e os primeiros caminhos.
6. **Claude Code, build e referência (TASK-CLAUDE).** `check_project` compara o hash do rodapé com o sha256 do template atual (função extraída de `install_template`). `enable` filtra por hook, não por entrada: tira só os comandos do AIFW e mantém a entrada se sobrar algo. `enable` e `check` validam a forma de `hooks` com `POLICY_CONFLICT`; o `doctor` envolve o check num `try`. `setup.py` apaga `build_lib/aifw` antes de `super().run()`. O gerador fixa `COLUMNS=80` e `NO_COLOR=1`.
7. **Avaliador (TASK-ASSESSOR).** `derive_signals` não aplica `AUTH_PATH` nem `DEPLOY_PATH` a arquivo de documentação; `constitution` e `frameworkCore` continuam. `review_extras` recebe a complexidade e monta a lista a partir da cascata; o prefixo vira `auth(?!or(s|ing)?$)`, que deixa de fora `author`, `authors` e `authoring` e mantém `authorization` e `authorize`.
8. **Docs (TASK-DOCS).** ADR-0075, CHANGELOG, `docs/cli.md`, `docs/claude-code.md`, `docs/spec-lifecycle.md`, `docs/impasse-prevention.md`, `docs/project-intake.md`, a skill `/aifw` e a referência gerada.

Cada tarefa segue TDD: o cenário do achado vira teste que falha, depois a correção.

## Decisions

- **Um só código novo, `BLOCKED`.** Reaproveitar `NOT_READY` obrigaria a separar por mensagem; um código por tipo de bloqueio seria mais do que o `main` precisa.
- **`init` dentro de projeto é recusado, sem flag para forçar.** Ninguém pediu projeto aninhado; a mensagem nome o `aifw.yaml` de cima.
- **`adopt apply` nunca reescreve entidade existente.** Quem quer redescobrir uma entidade apaga a entrada do catálogo; o apply a recria.
- **A descoberta segue o git.** Sem git, continua o inventário atual com a lista fixa de pastas.
- **`secrets scan --history` sem git é erro, não um estado novo `skipped`.** Um estado a mais exigiria mudar o gate e quem lê o resultado.
- **Drift de documento continua derrubando o gate.** Mudar isso contradiz REQ-CONTEXT-GATES e é decisão da pessoa (etapa 3). Aqui o gate só passa a dizer o motivo.
- **O piso do diff continua comparando com `HEAD`.** Usar o merge-base deixaria CRITICAL toda mensagem de uma branch que já tocou código sensível; é decisão da pessoa (etapa 3).
- **O limite do impasse continua contando só `failure`.** A doc e a skill divergem; decide-se na etapa 3.

## Risks and rollback

- **Scripts que esperam saída 1 em bloqueio** passam a receber 2. A doc (`docs/cli.md`) já prometia 2; o CHANGELOG avisa.
- **Comando rodado numa subpasta** passa a agir na raiz. É o comportamento que o hook já tinha; arquivos gravados antes em `subpasta/.aifw/` ficam órfãos e o CHANGELOG diz para apagá-los.
- **Ids repetidos em specs aceitas de projetos existentes** só bloqueiam quando um delta novo os acrescenta; specs atuais não são revalidadas.
- **Hash de contexto** muda uma vez para documentos gravados em CRLF: `context check` mostra `DOCUMENT_CHANGED` até o próximo `context index --write`.
- **`secrets scan` lendo `.aifw/changes/`** pode achar chave de exemplo em evidência antiga; a linha aceita o marcador `aifw:allow-secret`.
- **Matar a árvore de processos** vale só para o processo que o gate iniciou.
- **Rollback:** reverter o commit do squash. Nenhum formato de arquivo muda; o `CoreDumper` só acrescenta aspas, e o leitor antigo lê o resultado.
