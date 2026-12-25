# Revisão independente: hook-protections, rodada 5

Conferência final, restrita à correção dos dois achados da rodada 4 (`9c33225..5b4ccf3`), como a pessoa decidiu em 2026-12-25 (opção 1). As rodadas anteriores estão em `evidence/independent-review-1.md` a `-4.md`. A Security aprovou na rodada 4, sem achado provado. A seção abaixo foi devolvida pelo revisor e gravada pela sessão principal, resumida sem mudar achado nem severidade.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: c26013d7-a81a-42bf-b8e1-0fa9b7f1f32f. O Gemini revisou só por leitura; o invólucro rodou as duas árvores e 148 testes direcionados.

Os dois achados da rodada 4 foram corrigidos e se comportam como a `origin/main` (1e936ef). Nenhum achado provado; nada mais livre que a `origin/main` nos casos testados.

Ressalvas, todas de forma rara ou artificial:

1. `Write-Host $("Key: " + $env:X_API_KEY)` passa, como na main; o ADR não citava o corpo de `$( )`.
2. `"Key: $env:API_KEY" + ""` passa, como na main.
3. `Get-ChildItem "C:\x\"; (cd sub); git push --force origin "main"` não é separado, como na main; o limite do ADR descrevia só o `);` logo depois do caminho.
4. `GLUED_SEPARATOR` é quadrática em muitos `\"` soltos: 10000 levam 1,76 s.

Depois desta seção, o texto dos limites do ADR-0093 passou a cobrir as ressalvas 1 e 3.

## QA

Seção devolvida pelo `aifw-qa`, que não pôde gravar neste worktree, e gravada pela sessão principal, resumida sem mudar achado nem resultado. Gates e critérios conferidos em `6f66f24`, com o diff completo contra a `main`; textos corrigidos conferidos em `7d026b6`. Depois de `6f66f24` nenhum código mudou. As duas passagens reprovadas, só por textos, estão em `evidence/independent-review-5.md`.

Gates: `uv run aifw validate --change hook-protections` em `6f66f24` passou em `manifest`, `project-map`, `context-integrity`, `typecheck`, `lint`, `tests` (a suíte), `build`, `secret-scan`, `session-conformance` e `cli-docs`; só `independent-review` falhou, por falta da linha `Resultado:`. O `validate` final é da sessão principal.

Critérios (testes de `tests_python/test_hook_protections.py`; `evidence/before-fix.txt` grava a falha antes da correção):

| # | Evidência |
| --- | --- |
| 1 | `test_1_push_is_judged_by_the_branch_and_folder_it_runs_in`, `test_1_from_a_worktree` |
| 2 | `test_2_work_branch_pushes_gain_no_prompt`, `test_2_only_and_proves_the_change_on_the_default_branch`, `test_2_from_the_main_folder_on_main` |
| 3 | `test_3_unresolved_folder_or_branch` |
| 4 | `test_4_secret_files_are_denied`, `test_4_project_npmrc_runs` |
| 5 | `test_5_printing_a_secret_variable_is_denied`, `test_5_other_uses_of_the_variable_are_not_denied`, `test_screen_truth_table` |
| 6 | `test_6_deploys_ask`, `test_6_local_simulated_and_reads_gain_no_deploy_prompt` |
| 7 | `test_7_backslash_at_the_end_of_a_comment_does_not_join`, `test_7_the_same_joining_serves_the_reference_reader` |
| 8 | `evidence/compare-main.txt` |

Os 10 cenários da spec estão cobertos por `test_hook_protections.py`, `test_agent_autonomy.py` e `test_hook_gaps.py`. `git -C <worktree> push` sem destino não tem teste direto e foi conferido com `aifw hook explain` (allow).

Textos corrigidos: `docs/claude-code.md`, o ADR-0093 e o delta agora dizem que só Wrangler, Supabase, AWS e Serverless têm forma simulada livre, e que nas demais ferramentas a simulação pede. Nos textos em vigor procurados, nada mais ficou falso.

Standards: nenhum padrão documentado violado. Por juízo: possível duplicação entre o leitor de shell da regra de tela e o lexer; `reading_requests` acompanha a pasta em três estados; testes nomeados pela rodada da revisão.

Ressalvas:

1. A medição nos comandos reais gravados (critério 8) é anterior a `5b4ccf3`.
2. `grep ); .env`, com o `)` solto, fica mais livre que a `main`, fora das duas exceções do critério 8; é erro de sintaxe e está nos limites do ADR-0093.
3. `traceability.yaml` liga os cenários de `#` e SCN-AUTONOMY-SECRETS também a TEST-PROTECT, que não exercita `ls # gh pr merge 1` nem `printenv`; os outros testes ligados cobrem.
4. REQ-HOOK-ASK-DELETE-INSTALL cita só "deploy de produção"; convém citar também mudança em produção.
5. `design.md` não cita o `.npmrc` relativo depois de `cd`.

Resultado: aprovado com ressalvas
