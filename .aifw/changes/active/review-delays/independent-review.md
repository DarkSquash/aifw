# Revisão independente

Rodada 1 (diff `origin/main..2cf3f45`) reprovada pelo adversário com um achado: `evidence/independent-review-1.md`. O security não teve achados.

## Security

Rodada 1. Modelo: gemini-4-neon-high; conversation_id: aa045d8f-447b-4de8-abef-a7233531935f. Achados: nenhum. A correção da rodada 2 só devolve casos de `deny` ao `ask` que já existia; nada que pedia passa a rodar sem pergunta.

## Adversário

Rodada 2, sobre o diff `2cf3f45..580f7d2`. Modelo: gemini-4-neon-high; conversation_id: 0b365493-3018-4d9b-af84-6cb4433a6dd1. Uma chamada, 235 s, sem permissão negada.

Achados: nenhum. O achado 1 da rodada 1 está corrigido, reproduzido com `aifw hook explain`:

- `curl -s https://example.com && git commit -m x`: `ask`, com o motivo do commit.
- `ls .env && git commit -m x`: `ask`, com o motivo do segredo e o do commit.
- `echo x > f && curl -s https://example.com && git commit -m x`: `deny`, com a orientação de separar.
- `python gen.py && git commit -m x`: `deny`.
- `curl -s https://example.com && git commit -m x && git push --force origin feat/x`: `ask`.

Ressalvas, sem prova de falha:

- `proposal.md`, item 4 do escopo, cita só "escrita local", sem o código que o hook não lê; a spec e o ADR citam os dois.
- `design.md` mostrava o laço antigo: corrigido depois desta rodada.
- "Ou de segredo" na spec e nos docs é impreciso: `cat .env` junto do commit segue negado pela regra de leitura de segredo.
- A âncora `^\[exited with code` depende de a ferramenta gravar o aviso no início da linha.
- Faltam testes para escrita local somada a leitura externa e para leitura externa com force push; os dois casos foram reproduzidos e estão certos.

## QA

Diff conferido: `git merge-base HEAD origin/main` (0ec3bc7)..HEAD, 26 arquivos. O `final.patch` foi gerado contra `origin/main` já adiantado (6ac3f77, PR 59, Auto-fix) e por isso mostra como remoção as linhas de Auto-fix de `CHANGELOG.md`, `docs/claude-code.md`, da skill, de `projects-instructions.md` e de `test_project_work_rules.py`. Contra o merge-base essas remoções não existem (`projects-instructions.md` e `test_project_work_rules.py` nem aparecem no `git diff --stat`); não são escopo desta mudança.

Gates: `aifw validate --change review-delays` rodou uma vez (cerca de 4 min). Todos passaram (`build`, `cli-docs`, `context-integrity`, `lint`, `manifest`, `project-map`, `secret-scan`, `session-conformance`, `tests`, `typecheck`), exceto `independent-review`, que falhava só por faltar a linha `Resultado:` deste arquivo, escrita ao fim desta seção. `missingArtifacts` vazio. A suíte não foi rodada avulsa: o gate `tests` a cobre. `evidence/tests.txt` registra 1868 passed em 246,72 s.

Critérios da proposta:

- A1 (caminhos exatos e proibição de comando, subagente e web no pacote): coberto. `templates/claude/agents/aifw-security.md` e `aifw-adversary.md`, passo 2 (Glob, "caminho absoluto exato", "nunca escreva padrão", bloco "Regras de leitura"). Teste: `test_wrapper_package_lists_exact_paths_and_forbids_commands` em `tests_python/test_cascade_new_roles.py`, parametrizado nos dois.
- A2 (`timeout 600`, laço de até 165 s com saída do processo, sem nova tentativa por tempo esgotado): coberto. Passo 3 dos dois templates (`seq 1 33`, `grep -qE '"status"|^\[exited with code'`, `timeout: 175000`, "`exited with code 124`) não ganha nova tentativa"). Testes: o mesmo teste acima, `wrapper_command` (regex `timeout 600 agy`) e `test_wait_loop_ends_when_the_process_exits_without_an_envelope`, que executa o laço extraído de cada template contra um arquivo com `[exited with code 124]`.
- A3 (QA com laço, sem `sleep` fixo nem suíte avulsa; skill proíbe pedir a suíte): coberto. `templates/claude/agents/aifw-qa.md` linha 14; `templates/claude/skills/aifw-workflow/SKILL.md` ("o brief não pede a suíte"). Testes: `test_qa_waits_for_validate_and_never_runs_the_suite_alone`, `test_skill_briefs_exact_paths_and_not_the_suite`, e o teste do laço, que inclui o `aifw-qa`.
- A4 (commit com escrita local): coberto. `python/aifw/hooks.py` linhas 206-214 e 284-290. Testes em `tests_python/test_fewer_prompts.py`: `test_commit_beside_local_writes_is_denied_with_commits_allow` (inclui `python gen.py`, `eval`), `test_commit_beside_local_writes_still_asks_with_commits_ask`, `test_commit_beside_external_or_secret_work_asks_about_the_commit`, o caso de `git add -A && git commit -m x && git push` seguir sem pedir (testes existentes de commit ao lado de push) e `test_mixed_commit_message_says_to_split`; `tests_python/test_hooks.py` atualizado. Reprodução do adversário na rodada 2 registrada acima.
- A5 (Gemini real pelo invólucro novo sem permissão negada): coberto pelas três chamadas registradas neste arquivo e em `evidence/independent-review-1.md`: security 129 s (rodada 1), adversário 299 s (rodada 1) e 235 s (rodada 2), todas com envelope e sem permissão negada, e todas abaixo dos 600 s.
- A6 (suíte, ruff e gates): `validate` acima; `lint` e `typecheck` passaram dentro dele.

Cenários da spec: `SCN-ROLES-NEON-PACKAGE` e `SCN-SUBAGENTS-QA-ONE-RUN` verificados por `tests_python/test_cascade_new_roles.py`; `SCN-HOOK-COMMIT-BESIDE-REMOTE` por `tests_python/test_fewer_prompts.py`. `traceability.yaml` os liga (`verifiedBy`) e os artefatos existem.

Documentação: ADR-0078 novo; ADR-0072 e ADR-0073 com o status revisto; CHANGELOG com a entrada e a nota de rodar `aifw claude enable`; `docs/claude-code.md` (comando misto e a seção Neon); SKILL.md. O único `timeout 300` restante fora do teste é a entrada histórica do CHANGELOG (PRAC-20), correta como histórico. `project-map` e `context-integrity` passam.

Standards (`AGENTS.md`, sem `CONTRIBUTING.md` nem `CODING_STANDARDS.md`; ruff passou): sem violação. Smell, juízo: o laço de espera e o bloco "Regras de leitura" estão duplicados em `aifw-security` e `aifw-adversary` (Duplicated Code); é o padrão que os dois templates já tinham e o teste parametrizado os guarda juntos, então fica como está. `beside_write` em `hooks.py` não exclui itens com `beside_commit`; hoje esses itens só são `gh pr`/`gh issue`, que não são `filesystem-write`, então sem efeito.

Eixo Spec (revisor único das ressalvas, o adversário já rodou): nenhum requisito faltando, parcial ou implementado errado; nenhum comportamento não pedido.

Ressalvas, sem prova de falha:

- A branch está atrás de `origin/main` (PR 59 mexeu em `CHANGELOG.md`, `docs/claude-code.md`, na skill e em `projects-instructions.md`): é provável conflito em `CHANGELOG.md` e na skill ao mergear; resolver sem perder o Auto-fix do PR 59.
- `tasks.yaml` lista `README.md`, `HOW_TO_USE.md`, `PROJECT_MAP.md` e `.aifw/catalog.yaml` em TASK-DOCS, mas nenhum mudou; os gates `project-map` e `context-integrity` passam, então não há deriva.
- As ressalvas do adversário sobre o `aifw-qa` repetir a espera sem teto e sobre o `bash` do PATH no teste do laço seguem como estavam.

Resultado: aprovado com ressalvas
