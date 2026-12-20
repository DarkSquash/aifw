# Revisão independente — audit-structure-commands

Estado revisado: `64e9ca8..e45d6ba`. A rodada 1 (`64e9ca8..d91a465`) está em `evidence/independent-review-1.md`: a segurança não achou defeito provado e o adversário reprovou com um achado, corrigido no commit `e45d6ba`. Na rodada 2 só o adversário reviu, com o diff desde a rodada anterior. O modelo externo (Neon) não respondeu em nenhuma chamada; os revisores revisaram por conta própria. As seções abaixo foram devolvidas pelos revisores na resposta e transcritas pelo orquestrador.

## Security

Modelo: Claude (fallback); conversation_id: n/a (o Neon estava fora do ar, revisão feita sem `agy`)

Revisão da rodada 1, sobre `64e9ca8..d91a465`; o texto completo, com o que foi verificado, está em `evidence/independent-review-1.md`.

- A divisão do `hooks.py` foi conferida por AST: nenhuma função sumiu, e só mudaram as funções que a proposta lista.
- As regras novas só deixam o hook mais restritivo, como pretendido: `writes: denied` nega antes da allowlist, classificação desconhecida vale `restricted`, `tasks.yaml` ilegível mantém orquestração e escopo, a pasta `.git` fora da raiz é negada, vereditos antigos são apagados sem abrir nada.
- `claude disable` e `impasse close` são negados pelo hook no shell do agente e passam pela checagem de terminal na CLI.
- 16 testes próprios em pastas temporárias e 255 testes do repositório passaram.

### Achados

Nenhum achado provado.

### Ressalvas (sem prova, não reprovam)

1. `hook explain --file` sem `--tool` respondia `allow`: é o achado do adversário, corrigido em `e45d6ba`.
2. `impasse.close_case` fica fora de `shell.APPROVAL_CODE`; um script escrito de propósito para chamá-la resolve um impasse sem ser marcado como aprovação. Fora do modelo de ameaça (ADR-0034, ADR-0037).
3. A conversão de `/tmp` usa o diretório temporário do processo do hook; se `TEMP` ou `TMPDIR` diferirem do que o Git Bash monta, o hook cai em "opaco", como antes.
4. A pasta `.git` fora da raiz é negada em qualquer caminho, inclusive num repositório de teste em pasta temporária. Impacto baixo.
5. Corrigir o `tasks.yaml` ilegível de uma mudança aprovada agora pede confirmação. É pergunta, não negação.
6. `dataClassification` digitado errado passa a negar mais coisas; é o comportamento pretendido (A4) e o motivo cita o valor.

Não verificado pelo revisor: a suíte completa, o caminho no Linux fora o teste unitário, e o `aifw claude disable` de verdade num terminal.

## Adversário

Modelo: Claude (fallback); conversation_id: n/a (o Neon estava fora do ar, revisão feita sem `agy`)

Rodada 2, sobre a correção `d91a465..e45d6ba` (`python/aifw/cli.py`, `docs/cli-reference.generated.md`, `tests_python/test_structure_commands.py`), conferida contra REQ-HOOK-EXPLAIN e o A9.

### Achado 1 da rodada 1: fechado

- A correção: `explain` usa `args.tool or ("Bash" if args.command else "Edit")`. Com só `--file`, a chamada é avaliada como `Edit`.
- Prova: teste próprio em pasta temporária que compara `hook explain --file <caminho>` com o que o hook real decide (`hooks.pre_tool_use` com payload `Edit`, e também `Write`), para `.aifw/runs/x.jsonl`, `.git/hooks/pre-commit`, o arquivo de configuração do Claude Code em `.claude/`, `.aifw/policies/permissions.yaml`, `a.py` e `docs/x.md`, com caminho relativo e absoluto. Os três primeiros dão `deny` e os outros três `allow`, iguais ao hook real em todos os casos.
- `--command` sem `--tool` continua avaliado como `Bash`; `git push origin main` dá `ask`.
- Os 8 testes de `explain` e da ajuda de `impasse decide` passaram. A documentação está coerente com a correção.

### Ressalvas 1 e 2 da rodada 1: tratadas

- `--input` malformado (`tool_input` em texto ou lista, `tool_name` ausente ou numérico) sai com erro do AIFW e código 1, sem traceback.
- A ajuda de `impasse decide` e de `--reject` cita a rejeição, e a referência da CLI foi regenerada.

### Achados novos

Nenhum.

### Ressalvas (sem prova de defeito)

1. `tool_input` vazio no `--input` vira `{}` e o comando devolve `allow`, em vez de recusar a entrada. O hook real faz a mesma normalização, então o resultado bate com o do hook.
2. `--command` e `--file` juntos: o comando avalia só o `--command`, sem avisar. Já era assim antes da correção.

Nenhum achado provado; a revisão segue para o próximo revisor. O revisor não rodou a suíte completa nem testou no Linux.

## QA

Perfil de revisão: completo. Estado revisado: `HEAD 7b3be79` (código idêntico a `e45d6ba`: o `git diff e45d6ba HEAD` toca só `.aifw/changes/active/audit-structure-commands/`). Revisão feita pelo QA, que também faz o eixo Spec (o adversário não foi revisor único desta etapa, mas o conferi contra os critérios).

### Gates (rodados por mim em `7b3be79`)

- `ruff check .`: All checks passed. `ruff format --check .`: 225 files already formatted.
- `aifw context check --json`: status pass, sem findings. `aifw map check --json`: `current: true`. `aifw secrets scan --json`: pass, sem findings.
- Referência da CLI: `uv run ... generate_cli_reference.py --check` foi negado ao revisor pelo hook (o script também escreve). Fiz a mesma comparação em memória, `render() == docs/cli-reference.generated.md`: `True`. A execução do CI (`--check` com `uv`) fica para o PR.
- `aifw spec validate audit-structure-commands`: válido. `aifw spec analyze audit-structure-commands --json`: `findings: []`, status pass.
- Suíte completa, `.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider`: `1855 passed in 217.52s`, Windows, igual a `evidence/tests.txt`. Os três arquivos da mudança também passam sozinhos.
- Linux: não verificado por mim. Só o CI do PR cobre (limite, não achado). Os casos de Git Bash de ponta a ponta são `skipif` fora do Windows; a conversão é coberta no Linux pelo teste unitário `test_gitbash_path_converts_only_on_windows`.

### Critérios de aceitação

- A1: conferido por AST contra `64e9ca8:python/aifw/hooks.py`. Nenhuma função ou constante sumiu, exceto `CONTROL`, que virou `RUNS_NOTE_PATHS` (proposta item 7). 14 funções mudaram de corpo: `pattern_files`, `approved_plans`, `edited_file`, `session_edit`, `control_target`, `screens_mkdir`, `reviewer_change`, `project_settings`, `deletes_aifw`, `item_findings`, `evaluate`, `record`, `session_start`, `summarize_runs`; cada uma casa com um item das sobras (sec-4, sec-7, win-8, win-10, hooks-6, hooks-12, retenção). Nomes novos: `edit_target`, `RUNS_NOTE_PATHS`. Nenhum dos três módulos novos importa `hooks` (`grep` e `test_new_modules_do_not_import_the_entry`). `test_entry_names_stay_in_hooks` cobre a entrada. Ressalva 1 abaixo sobre o texto "corpo igual".
- A2: `assessment.SENSITIVE_FILES` lista os três módulos e o `indirect.py`; `test_a_diff_in_a_hook_module_calls_security`. `.aifw/permissions.yaml` `sessionPaths` lista os três; `test_session_paths_cover_the_hook_core`.
- A3: `permissions.decide_action` confere `denied` antes da allowlist; `test_writes_denied_denies_allowlisted_and_unknown_services` (sem `denied`, o de fora pede; com `denied`, os dois negam com `policy-denies-external-write`).
- A4: `common.data_classification`; `test_data_classification_reads_unknown_as_restricted`, `test_unknown_classification_denies_the_hook_write_with_the_value`, `test_unknown_classification_blocks_the_assessor`.
- A5: `test_unreadable_tasks_keep_orchestration_and_scope` (principal deny, subagente ask), mais `test_unreadable_change_yaml_is_still_skipped` para o limite.
- A6: `test_rm_of_the_aifw_folder_by_gitbash_path_asks` e `test_a_script_in_gitbash_tmp_is_read` (Windows); `test_gitbash_path_converts_only_on_windows` mostra que com `windows=False` o texto não muda.
- A7: `test_worktree_git_file_and_main_git_folder_are_core`.
- A8: `test_session_start_prunes_old_verdicts_only` (31 dias some, 1 dia fica, `approvals/` não é tocado).
- A9: `test_explain_reports_the_decision_without_writing` (`deny` para `spec approve`, `ask` para `git push origin main`, `allow` para `git status`, igualdade por `--input`, snapshot de arquivos igual antes e depois), `test_explain_file_alone_is_an_edit`, `test_explain_rejects_*`.
- A10: `test_disable_undoes_enable_and_keeps_what_the_person_wrote` (hook da pessoa fica, cópia editada fica e é listada, chave `MINE` do headroom fica, `aifw.yaml` e `.aifw/` iguais, `enable` depois restaura e `check_project` limpo), `test_disable_refuses_a_malformed_settings_file`, `test_agent_cannot_disable` (CLI sai 2 com `APPROVAL_REQUIRED` e `settings.json` intacto; hook devolve `deny`). `shell.APPROVALS` lista `claude disable`. Não rodei o comando real num terminal (vedado).
- A11: `test_reject_returns_the_case_to_open_and_keeps_edits_frozen`, `test_decide_reject_through_the_cli`, `test_close_resolves_and_unfreezes` (inclui `deny` do hook para `impasse close` e `NOT_READY` ao fechar de novo), `test_open_with_an_existing_id_is_an_aifw_error`. `shell.APPROVALS` lista `impasse decide` e `impasse close`; `schemas/impasse.schema.json` tem `closure`.
- A12: `test_pyproject_and_package_agree_on_the_version` e `test_version_number_is_written_only_in_its_two_files` (só `python/aifw/__init__.py` entre `python`, `tests_python`, `scripts`, `.github`); `scripts/verify_wheel.py` lê o `pyproject.toml`; o CI usa `dist/aifw_cli-*-py3-none-any.whl` com `shell: bash`.
- A13: Windows e gates acima conferidos; Linux só pelo CI do PR; referência da CLI atual.

### Cenários dos deltas

Os 13 cenários do `traceability.yaml` (`SCN-ASSESSOR-HOOK-CORE`, `SCN-AUTONOMY-WRITES-DENIED`, `SCN-AUTONOMY-CLASSIFICATION-UNKNOWN`, `SCN-HOOK-BROKEN-PLAN`, `SCN-HOOK-GITBASH-PATHS`, `SCN-HOOK-WORKTREE-GIT`, `SCN-HOOK-VERDICT-RETENTION`, `SCN-AIFW-VERSION-SOURCE`, `SCN-HOOK-EXPLAIN`, `SCN-HOOK-DISABLE`, `SCN-HOOK-DISABLE-AGENT`, `SCN-AIFW-IMPASSE-REJECT`, `SCN-AIFW-IMPASSE-CLOSE`) apontam para um dos três arquivos de teste, e cada um tem teste com o comentário `# SCN-...` correspondente. Os arquivos existem e os testes passam.

### Documentação

ADR-0077 (accepted, L3, 15 decisões, limites, consequências e reversão) bate com o código nos pontos conferidos: ordem de import, `denied` antes da allowlist, `restricted` para valor desconhecido, `tasks.yaml` com plano vazio, `gitbash_path`, `edit_target`, `RUNS_NOTE_PATHS` em `hook_session`, `closure` no schema, `shell.APPROVALS`. CHANGELOG, `docs/claude-code.md`, `HOW_TO_USE.md`, `docs/impasse-prevention.md`, `docs/windows-wsl.md`, `docs/security.md`, o texto do `aifw-security`, a skill `aifw-workflow` e o catálogo dizem o que o código faz (disable, explain, reject, close, retenção, avisos de atualização). `PROJECT_MAP.md` atual.

### Eixo Standards

Aplicados os padrões do repositório (ruff limpo, nomes e estilo dos módulos vizinhos, mensagens em inglês no código e docs em português) e a lista de smells do `code-review`. Nada que viole padrão documentado. Smells de juízo, sem prova de defeito: o parâmetro `help` em `option()` sombreia o builtin; `explain` em `cli.py` importa `hooks` dentro da função (mesmo padrão dos outros comandos); `claude disable` apaga o `.claude/settings.json` quando fica vazio (comportamento coerente com o `enable`, que o recria).

### Achados

Nenhum achado provado.

### Ressalvas (sem prova, não reprovam)

1. A frase "as funções mudaram de lugar com o corpo igual" (ADR-0077 decisão 1, CHANGELOG, A1 e item 1 da proposta) vale para a divisão, mas 14 funções também mudaram de corpo pelas sobras do mesmo commit. Cada mudança casa com um item listado e foi coberta pela revisão de segurança; é só precisão do texto.
2. O Linux não foi rodado: o CI do PR decide (a conversão do Git Bash é `skipif` fora do Windows).
3. `aifw claude disable` real num terminal, e o `generate_cli_reference.py --check` via `uv`, não foram rodados por mim (o segundo foi negado ao revisor; fiz a comparação equivalente em memória).
4. As ressalvas das seções Security e Adversário seguem como estão.

Resultado: aprovado com ressalvas
