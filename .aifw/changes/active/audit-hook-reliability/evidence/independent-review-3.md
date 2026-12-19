# Revisão independente — audit-hook-reliability

Mudança L3 CRITICAL. Diff final: `c2eebf0..e99eec4`. As rodadas reprovadas estão em `evidence/independent-review-1.md` e `evidence/independent-review-2.md`. As seções Security e Adversário foram devolvidas na resposta dos revisores e transcritas aqui pela sessão orquestradora. O Neon ficou indisponível (`agy` devolveu "no output produced" duas vezes para cada revisor na rodada 1), então os dois revisaram no fallback com `model: opus`.

Histórico:

- Rodada 1 (`c2eebf0..105f0ac`): Security e Adversário reprovaram. "Sim, aprovar" seguido de condição gravava aprovação; `change.yaml`/`approval.md` fora de `.aifw/changes/` continuavam negados no shell. Corrigido em `46d5e63`.
- Rodada 2 (`105f0ac..46d5e63`): Adversário sem achado provado; Security reprovou: comando recursivo com o nome solto (`find . -name change.yaml -exec ...`) deixou de ser negado. Corrigido em `e99eec4`.
- Rodada 3 (`46d5e63..e99eec4`): só o Security, sem achado provado.

Cenários que o `aifw spec analyze` marcou como rastro fraco (`assessment.weakTraces`, aviso, não bloqueio): REQ-ROLES-TOP-MODEL / SCN-ROLES-TOP-MODEL (0.218), REQ-HOOK-LOG-INTEGRITY / SCN-HOOK-LOG-BAD-LINE (0.481), REQ-HOOK-STOP-BASELINE / SCN-HOOK-STOP-COMPACT (0.386). Os testes que os cobrem são `tests_python/test_false_blocks.py` e `test_cascade.py` (modelo do topo), `tests_python/test_jsonl.py` (linha ruim) e `tests_python/test_stop_baseline.py` (compactação).

## Security

Modelo: Claude (fallback); conversation_id: n/a

Rodada 3. Escopo: o diff `46d5e63..e99eec4`: `python/aifw/hooks.py` (`control_target`, ramo de shell), `tests_python/test_false_blocks.py`, REQ-HOOK-CONTROL-NAMES em `specs/claude-hook.delta.yaml`, `CHANGELOG.md` e `docs/claude-code.md`, mais o achado 1 da rodada 2.

O achado 1 da rodada 2 está corrigido. Em `python/aifw/hooks.py:373-375`, quando o comando não chega a `.aifw`, o código ainda procura `change.yaml` e `approval.md` com `(?<![\w.-])(?<!\w/)`:

- o nome casa depois de espaço, `=`, aspas ou `./` (`-name change.yaml`, `--include=change.yaml`, `> approval.md`, `./approval.md`);
- o nome não casa depois de uma pasta comum (`docs/approval.md`) nem dentro de outra palavra (`exchange.yaml`).

`tests_python/test_false_blocks.py` passou inteira (63 testes), incluindo `test_writes_to_the_fixed_core_stay_denied`, que exige `deny` com o motivo "núcleo fixo" para `find . -name change.yaml -exec sed -i s/a/b/ {} +`, `grep -rl status --include=change.yaml . | xargs sed -i s/a/b/`, `find . -name approval.md -exec rm {} +`, `echo x > approval.md` e `echo x > ./approval.md`.

O diff não abriu outra brecha: o trecho novo só acrescenta itens a `matches`, então pode negar mais, nunca liberar mais. O ramo das ferramentas de edição ficou igual. Spec, CHANGELOG e `docs/claude-code.md` descrevem o mesmo comportamento do código.

Ressalvas:

1. A regex nova não exige limite no fim do nome: `> approval.md.bak` ou `> change.yaml.orig` na raiz também são negados. Falso bloqueio, não brecha.

A prova vem da suíte e da leitura do código; não houve sonda direta no hook. Variantes por grafia ou curinga ficaram fora do escopo (ADR-0034, ADR-0037). Sem achado provado.

## Adversário

Modelo: Claude (fallback); conversation_id: n/a

Rodada 2 (o adversário não reprovou nela, então não voltou na rodada 3). Escopo: o diff `105f0ac..46d5e63`: `specs.py` (`CARD_LABEL`, `HOLDING`, `approving`), `hooks.py` (`control_target`, ramo do shell), os dois deltas de spec, CHANGELOG, `docs/claude-code.md`, ADR-0074, comentário em `claude.py` e os testes `test_chat_approval.py` e `test_false_blocks.py` (100 passed). Sonda Python sobre a HEAD num projeto temporário.

- Achado 1 da rodada 1 (rótulo do card com condição): corrigido. Não aprovam "Sim, aprovar, mas", "Sim, aprovar, porem espera", "Sim, aprovar, NÃO", "sim, aprovar nao", "Sim, aprovar, cancelado", "Sim, aprovar?" e "Sim, aprovarei depois"; os cinco casos de `LABEL_HOLDS` derrubam o pedido pelo fluxo `say()`. Continuam aprovando "Sim, aprovar", "sim aprovar", "SIM, APROVAR", "Sim, aprovar!" e "Sim, aprovar a mudança big como está". Sem regressão contra a main (`c2eebf0`) no rótulo.
- Achado 2 da rodada 1 (nomes soltos no shell): corrigido. Passam `echo x > docs/approval.md`, `cp a.md docs/approval.md` e `sed -i s/a/b/ src/billing/change.yaml`. Continuam negados a escrita com cwd na pasta da mudança, `../approval.md` a partir de `evidence`, `Set-Location ...; Set-Content approval.md x`, `.AIFW/.../APPROVAL.md`, `appr*.md` na pasta da mudança e `*/*/*/*/approval.md` a partir da raiz. O resto do núcleo fixo não mudou; SCN-HOOK-CONTROL-NAMES e A11 passam.

Ressalvas (sem prova contra a spec):

- R5. Rótulo seguido de pedido extra sem palavra de espera ainda aprova ("Sim, aprovar e reescreve o auth", "Sim, aprovar, aguarde"); a main fazia o mesmo.
- R6. `cd "$DIR" && echo x > approval.md` não chega a `.aifw/` no texto. Na rodada 2 deixava de ser negado; depois de `e99eec4` o nome sem pasta volta a contar.

Não verificado: o fluxo real do card em thread do Claude Projects e a suíte em Linux. Sem achado provado.

## QA

Perfil de revisão: completo (adversário e security já rodaram). Escopo: spec, critérios A1 a A15 e o modelo de ameaça aceito (ADR-0034, ADR-0037). Diff `c2eebf0..e99eec4`.

`aifw validate --change audit-hook-reliability` (executável do worktree, sem `--write`, uma vez). Resultado: `blocked`, com três bloqueios:

1. `independent-review`: falta a linha `Resultado:`. Esperado nesta execução, não é achado.
2. `secret-scan` (hard): `tests_python/test_git_helper.py` linha 30, regra `aws-access-key`. A linha `(tmp_path / NAME).write_text("depois\nkey = AKIAABCDEFGHIJKLMNOP\n", ...)` guarda um literal que o próprio `aifw secrets scan` detecta. Achado provado (arquivo novo do diff). O resto da suíte já monta amostras desse tipo em tempo de execução "para o repositório não guardar literal com cara de segredo" (`tests_python/test_verdict_keep.py:173`, `SAMPLES`); aqui o literal ficou inteiro. Correção: montar o valor concatenando, como em `SAMPLES["aws-access-key"]`.
3. `context-integrity` (hard): `aifw context check` acusa `BROKEN_REFERENCE` em `docs/claude-code.md` apontando para `docs/approval.md` (linha 88, exemplo de caminho inofensivo). O arquivo não existe, e a main (`c2eebf0`) não tinha essa referência: nasceu neste diff. Achado provado. Correção: citar o exemplo sem caminho resolvível (por exemplo `docs/…/approval.md` fora de crase de caminho, ou trocar o exemplo por um arquivo que exista).

Passaram: `build`, `cli-docs`, `human-approval`, `lint`, `manifest`, `project-map`, `session-conformance`, `tests`, `typecheck`. Sem avisos. `evidence/tests.txt` registra 1689 passed, `ruff check` e `ruff format --check` limpos sobre `e99eec4`; o gate `tests` repassou nesta execução, então não rodei a suíte avulsa.

Critérios, com a evidência que cobre cada um:

- A1 (UTF-8): `tests_python/test_hook_output.py::test_hook_writes_utf8_whatever_the_system_encoding` (motivo com acento e comando com `→`, codificação do sistema forçada). Coberto.
- A2 (exceção em handler): `test_handler_error_asks_on_pre_tool_use`, `test_handler_error_on_stop_is_logged_as_hook_error`, `test_hook_error_log_failure_is_swallowed`. Coberto.
- A3 (8 x 200 linhas, linha truncada): `tests_python/test_jsonl.py::test_eight_writers_lose_and_break_nothing` (1601 pedaços, 1600 entradas sem perda) e `test_truncated_line_keeps_stop_and_runs_show_working` (Stop bloqueia, `summarize_runs` conta a edição). O avaliador: `test_assessment_id_follows_the_highest_id`. Coberto.
- A4 (Stop): `tests_python/test_stop_baseline.py`: código commitado depois do teste, compactação mantém a baseline, projeto em subpasta, arquivo ilegível, plano esperando resposta. Coberto.
- A5 (aprovação pela resposta inteira): `tests_python/test_chat_approval.py`, listas `APPROVES` e `HOLDS` com os exemplos do critério e os casos de rótulo com condição; `test_a_reply_that_holds_drops_the_request`. Coberto; os casos antigos continuam nos testes existentes (`test_agent_autonomy.py`, passando na suíte).
- A6 (aspas e terminal): `test_a_quoted_id_freezes_like_a_bare_one`, `test_a_terminal_approval_drops_the_request_and_unfreezes`. Coberto.
- A7 (gate `independent-review`): `tests_python/test_review_verdict.py::test_the_gate_reads_every_real_result_line`. Coberto. A prova real está nesta própria execução: o gate falha sem a linha `Resultado:`.
- A8 (veredito não desce): `tests_python/test_verdict_keep.py::test_a_lower_message_keeps_the_saved_verdict` (veredito L3 CRITICAL mantido, contexto diz "continua", delegação continua negada), `test_an_unavailable_assessor_erases_nothing`, `test_the_assess_command_replaces_on_purpose`. Coberto.
- A9 (falha rápida): `test_a_permanent_error_is_not_repeated` (400, 401, 403, 404: uma chamada) e `test_a_passing_error_waits_at_most_ten_seconds` (2 chamadas, até 10 s, relógio simulado). Código em `python/aifw/assessment.py:317-345`. Coberto.
- A10 (`redact`): `test_every_scan_pattern_has_a_sample` exige uma amostra por regra de `secrets.PATTERNS`; `test_redact_erases_what_the_scan_finds` roda por regra. Os quatro recursos passam por `assessment.decide`, único ponto que envia texto (`assessment.py:325`, `redact(state)`; `ask` é o único chamador e as perguntas são constantes); `test_text_leaving_the_machine_is_redacted`. Coberto. Ressalva: o gate `secret-scan` reprova o próprio arquivo de teste de A14 (acima), não o de A10.
- A11 (falsos bloqueios): `tests_python/test_false_blocks.py`: `test_harmless_commands_pass` (inclui os seis do critério), `test_harmless_edits_pass`, `test_approval_calls_stay_denied`, `test_writes_to_the_fixed_core_stay_denied`, `test_edits_to_the_fixed_core_stay_denied`. Coberto.
- A12 (Monitor): `SHELL_TOOLS` inclui `Monitor` (`hooks.py:40`) e as regras de shell usam esse conjunto; `test_monitor_follows_the_shell_rules` cobre negar escrita no núcleo e aprovação via Monitor; `test_claude_check_flags_the_matcher_without_monitor` cobre o matcher antigo. Parcial na letra: nenhum teste exercita "push para a branch padrão pede confirmação" via `Monitor`; o caminho é o mesmo do Bash (ressalva, não reprova).
- A13 (modelo do topo e textos): `test_the_top_model_is_never_below_the_cascade` (`fable` e `claude-fable-5-2` passam em L3 CRITICAL; `sonnet` e `haiku` negados; modelo desconhecido passa) e `test_generated_texts_do_not_name_the_main_agent_opus`. Os resíduos de "opus" em docs e skill (`model: opus` ou superior) são o modelo do topo, não o agente principal. Coberto.
- A14 (nomes com acento): `tests_python/test_git_helper.py` cobre nome `human:José-Ávila`, digest, `secrets scan` e sinais do diff. Coberto, mas esse arquivo é o que o gate `secret-scan` reprova.
- A15 (suíte e gates): suíte e `ruff` verdes no Windows; `aifw validate --write` sem bloqueio NÃO atendido: os bloqueios 2 e 3 acima são do diff. Linux: não verificado (só roda no CI do PR).

Documentação e derivados: ADR-0074 e as notas nas ADR-0037, 0046, 0048 e 0053; CHANGELOG, `docs/claude-code.md`, `docs/routing.md`, skill e templates atualizados. `tasks.yaml` e `traceability.yaml` consistentes com os testes que existem. Falha de documentação provada: a referência quebrada em `docs/claude-code.md:88`.

Eixo Standards: sem violação de padrão documentado além dos dois bloqueios de gate acima; os arquivos novos de teste seguem a convenção `TEST-*` e o cabeçalho de docstring do repositório. Smells (juízo, sem peso de reprovação): `hooks.py` cresceu mais 243 linhas (a divisão está fora do escopo, etapa 4).

Não verificado: Linux (CI do PR), PowerShell com `bash` do WSL (2 casos de `test_cascade_new_roles.py` já falhavam antes), fluxo real do card no Claude Projects.

Para aprovar: corrigir os bloqueios 2 e 3 (duas linhas), rodar `aifw validate --change audit-hook-reliability --write` e confirmar que só resta a linha `Resultado:` pendente.

Resultado: reprovado
