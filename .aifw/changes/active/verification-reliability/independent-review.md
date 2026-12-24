# Revisão independente — verification-reliability

Rodadas anteriores, reprovadas e corrigidas: `evidence/independent-review-1.md` e `evidence/independent-review-2.md`. Rodada 3 sobre o commit 82f0eb6.

## Security

Modelo: gemini-4-neon-high; conversation_id: f6bb3e9b-f614-40f6-93ba-c6202673a99b

Os dois restos da rodada 2 foram corrigidos (commit substituído por amend ou reset; validate de mudança L0 na linha de outro teste). Sem achado novo. `test_stop_baseline.py` e `test_verification.py`: 128 passaram. Permissões não mudaram.

Ressalvas: abreviação do argparse (`--ch x`) e `validate --change <L0> && spec archive <L0>` na mesma linha, não testadas. O texto do `design.md`, ponto 4, foi corrigido depois da rodada.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 079bac47-2690-4922-b947-66176ce0dc52

Os dois restos foram corrigidos, conferidos com as reproduções da rodada 2 (7 passaram). Nenhum achado provado novo. Ressalvas: abreviações do argparse e `npx -v vitest`, sem teste.

## QA

Sobre o commit 2e9e047.

### Validate

`uv run --no-sync aifw validate --change verification-reliability`, uma vez: código 2, com um único bloqueio, `independent-review` (faltava a linha `Resultado:`, esperado). Passaram `manifest`, `project-map`, `context-integrity`, `typecheck`, `lint`, `tests`, `build`, `secret-scan`, `session-conformance` e `cli-docs`; sem avisos nem artefato ausente. Depois dessa execução bloqueada o log da sessão não ganhou entrada `Validate`.

### Critérios de aceitação

| # | Evidência (rodou no gate `tests`, salvo indicação) |
| --- | --- |
| 1 | `tests_python/test_verification.py`: `test_a_background_test_does_not_verify` (Bash e PowerShell, `run_in_background` e `backgroundTaskId`), `test_a_background_launch_that_fails_stays_a_failure`, `test_the_stop_reason_mentions_background_only_after_one` |
| 2 | mesmo arquivo: `test_validate_records_its_own_verification` (pass e warning), `test_validate_of_a_change_records_too`, `test_code_edited_while_validate_runs_stays_pending`, `test_code_edited_during_a_foreground_validate_stays_pending`, `test_validate_that_verifies_nothing_records_nothing` (bloqueio e L0), `test_validate_outside_a_logged_session_creates_no_log`. Nesta sessão, `CLAUDE_CODE_SESSION_ID` é o nome do log em `.aifw/runs/` |
| 3 | `test_a_command_that_runs_no_test_does_not_verify` (`--version`, `--help`, `--collect-only`, `--level L0` e afins), `test_validate_of_an_l0_change_does_not_verify`, `test_a_line_with_an_l0_validate_does_not_verify` |
| 4 | `test_a_test_runner_that_passes_verifies`: todos os executores do critério e a forma com `npx` |
| 5 | `tests_python/test_stop_baseline.py`: `test_code_pulled_from_the_default_branch_is_not_charged` (commit próprio enviado à branch de trabalho continua cobrado), merge, fast-forward, rebase, amend, reset, volta ao conteúdo da padrão e exclusão |
| 6 | `test_stop_waits_for_a_locked_log` e `test_a_lock_past_the_limit_still_raises` (só Windows; nos outros sistemas a trava não bloqueia leitura) |
| 7 | Conferido agora com um plugin de pytest fora do projeto que retira cada regra em memória. Sem `opaque` em `REVIEWER_KINDS`: 2 falhas em `test_reviewer_can_review_and_probe` (qa e tester). Sem o bloqueio por artefato ausente: `test_change_validation_blocks_on_a_missing_artifact` falha |
| 8 | `evidence/compare-main.txt`: 538 casos, 0 diferenças, regravado no último commit de código (82f0eb6). Corroborado: o diff de `shell.py` não toca `is_test` nem `analyze`, e `runs_tests`, `verification_visible` e `validate_runs` só são usados por `hook_session.py` |

Antes da correção os testes novos falhavam: `evidence/before-fix.txt`, `before-fix-2.txt` e `before-fix-3.txt`.

### Cenários da spec

SCN-HOOK-BACKGROUND-LAUNCH (critério 1), VALIDATE-RECORDS (2), TEST-NOT-RUN (3), TEST-RUNNERS (4; decisões iguais pelo 8), STOP-PULL (5) e LOG-LOCKED (6). Os cenários mantidos (STOP-COMMITTED, COMPACT, SUBFOLDER; LOG-BAD-LINE, CONCURRENT) seguem em `test_stop_baseline.py` e `test_jsonl.py`. O delta preserva todos os cenários atuais dos dois requisitos modificados.

### Textos em vigor

Procurados: "verificação/verified", "segundo plano/background/run_in_background", `Stop`, `ADR-0074`, `REQ-HOOK-STOP-BASELINE`, `REQ-HOOK-LOG-INTEGRITY`, `session-conformance`, `baseline`, `is_test/runs_tests/verification_visible/read_jsonl`, executores e "não conta", `aifw validate` descrito como só leitura, `aifw runs show`. Conferidos docs, README, HOW_TO_USE, `.aifw/specs/current/`, templates, mensagens e comentários do código, CHANGELOG não lançado e os ADR que aparecem (0018, 0019, 0020, 0034, 0037, 0074, 0084). Nenhum trecho ficou falso. A spec atual muda pelo delta no archive; o ADR-0074 tem a linha de emenda. ADR-0089, `docs/claude-code.md`, skill, `aifw-qa.md` e CHANGELOG (com "Atenção ao atualizar") atualizados; `cli-docs` e `project-map` passaram.

### Standards

Sem violação de padrão documentado. Juízo, sem exigir mudança: `readings(command)` é percorrido por três funções na mesma gravação; a listagem de testes está dividida entre `NOT_A_RUN`, `NOT_A_RUN_FOR` e o `listing` de `verifies`; `cli.py` remonta o texto do comando sem `--write`.

### Ressalvas

1. A branch está um commit atrás de `origin/main` (a2fcc61, PRAC-58), e `git merge-tree` mostra um conflito em `CHANGELOG.md`. Fazer o merge antes do PR, mantendo o texto do PRAC-58. O diff de dois pontos contra essa `main` mostra o PRAC-58 como removido; o diff de três pontos confirma que a branch não toca nesses trechos.
2. `npx -v vitest` é contado como teste (`runs_tests` devolve `True`). Que o `npx` só mostre a versão nesse caso não foi conferido por execução.
3. O script da comparação do critério 8 não está no repositório; o arquivo guarda só o resumo.
4. Não há saída gravada de uma sessão real para os critérios 1 e 2: os testes simulam o payload e os gates.
5. Seguem abertas as das rodadas anteriores: abreviações do argparse e a contagem dupla de um `validate` em primeiro plano em `runs show`.

Resultado: aprovado com ressalvas
