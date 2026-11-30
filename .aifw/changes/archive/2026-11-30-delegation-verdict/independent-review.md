# Revisão independente — delegation-verdict (rodada de correção 2)

## Adversário

Escopo: só o diff desde a rodada 1 (`round2.diff`). Isso inclui:

- `hooks.AIFW_COMMAND`, prefixo agora compartilhado por `ASSESS_COMMAND` e `REQUEST_APPROVAL`, e o `ASSESS_COMMAND` ancorado no início da linha de comando;
- `hooks.assessed_here`: falha grava `unavailable`, sucesso sem JSON não muda nada e status diferente de `recorded` grava `unavailable`;
- `design.md` (Approach 3 e Decisions), ADR-0053 (item 2) e `docs/claude-code.md`;
- os testes novos em `tests_python/test_delegation_verdict.py`.

A referência é o achado 2 e a ressalva 1 de `evidence/independent-review-2.md`. Rodei tudo a partir do worktree com `PYTHONPATH="python;tests_python" python -m pytest`, com as sondas fora do projeto.

### Achado 2 da rodada anterior: corrigido

- A sonda da rodada anterior (`scratchpad/probe3/test_probe3.py`, com `grep -rn "aifw change assess" docs/`, `git log --oneline --grep "aifw change assess"` e `aifw change assess --help`) passa agora: 3 passed. Antes eram 3 failed. O veredito L3 CRITICAL fica gravado e `aifw-quick` continua negado.
- Também está coberto o caminho que o achado não testou: o comando não-assess que falha (exit 1). Na sonda nova `scratchpad/probe4/test_probe4.py::test_failing_non_assess_keeps`, `rg -n "aifw change assess" docs/`, `git commit -m "doc: aifw change assess"`, `grep aifw change assess`, `# aifw change assess` e `cat docs/aifw change assess`, todos com exit 1, mantêm o veredito.
- A ressalva 1 anterior, sobre `--help` apagar um L3 CRITICAL, foi resolvida: um sucesso sem JSON não muda nada. O `design.md` (Approach 3, linha 11; Decisions, linha 17) e o ADR-0053 (item 2) foram atualizados com a mesma regra, e o texto de `docs/claude-code.md` diz o mesmo.
- O comportamento de `REQUEST_APPROVAL` continua igual. A regex é a mesma concatenação de antes, com `IGNORECASE`. A suíte completa passa: `tests_python` 2909 passed. `test_delegation_verdict.py` mais `probe3` dão 35 passed.

### Correção sem defeito provado

Não encontrei cenário dentro da spec em que a correção falhe.

### Ressalvas (não reprovam)

1. Separador dentro de aspas: `echo "x; aifw change assess"` com exit 1 grava `unavailable` (probe4, 1 failed). É o limite conhecido de `REQUEST_APPROVAL`, que o brief exclui.
2. Formas que o reconhecimento não cobre: `uv run --project . aifw ...`, `py -3 -m aifw ...`, `& "C:\Program Files\aifw\aifw.exe" ...` e `time aifw ...` não casam com `ASSESS_COMMAND` (probe4, 4 failed). O `design.md` (linha 11) pede de forma literal o mesmo reconhecimento de `REQUEST_APPROVAL`, então está conforme. Consequências:
   - Sem veredito, a delegação continua negada até o agente rodar a forma que a negação indica. Isso não trava a sessão.
   - Com um veredito anterior, a nova avaliação não é gravada e o veredito antigo continua valendo.
3. Saída misturada: `aifw change assess ... && echo ok` (ou qualquer texto depois do JSON) é "sucesso sem JSON" e mantém o veredito anterior. Se esse veredito era de uma tarefa FAST anterior e a nova é CRITICAL, `aifw-quick` passa. Isso segue a regra escrita no `design.md` (linha 11) e na rodada anterior virava `unavailable`, que libera tudo, então não é regressão. Está registrado só como limite: o veredito vale para a última avaliação gravada, não para a tarefa atual.
4. As ressalvas 2, 4 e 5 da rodada 1 continuam como estavam.

## QA

Perfil de revisão: completo. Rodado a partir do worktree; modelo de ameaça é erro do agente, não falsificação (ADR-0034).

### Critérios de aceitação

- AC1 (relay de abertura e relay com citação da pessoa são avaliados, sem tags nem `<session-context>`): coberto por `tests_python/test_delegation_verdict.py::test_the_task_text_of_an_envelope`, `test_a_relay_that_opens_a_thread_is_assessed_from_the_note` e `test_a_relay_with_the_persons_message_is_assessed_without_the_session_context` (SCN-ASSESSOR-ENVELOPE-TASK). Código: `channel.task_text` e `hooks.user_prompt` (`task = relayed if relayed is not None else (task_text(raw) or prompt)`; a aprovação continua em `person_message`).
- AC2 (`aifw-quick` sem veredito é negado com `aifw change assess`; passa depois de assess): `test_a_delegation_without_a_verdict_is_denied_until_assess_runs` (SCN-ASSESSOR-DELEGATION-NO-VERDICT), que também prova que um assess de subagente (`agent_type`) não conta.
- AC3 (L1 SAFE nega `aifw-quick` e `aifw-executor` com haiku, aceita `aifw-executor` e `aifw-quick` com sonnet; L3 CRITICAL nega `aifw-executor` sem opus): parametrizados `test_l1_safe_needs_the_executor[*]` e `test_l3_critical_needs_opus[*]` (SCN-ASSESSOR-DELEGATION-BELOW); a mensagem de negação traz o veredito, o executor exigido e "descer nunca". Conferi `required_rank` contra a regra descrita (FAST fora de L3 = 1, L3 CRITICAL = 3, resto = 2).
- AC4 (subagente, revisores, `tasks` desligado e `unavailable` não são barrados): `test_subagents_and_tasks_off_are_not_held`, `test_an_unavailable_assessor_does_not_hold_the_delegation`, `test_no_verdict_and_no_key_does_not_hold_the_delegation`, `test_a_failed_assess_unlocks_the_delegation`, `test_an_assess_that_records_nothing_is_unavailable`, e os revisores dentro de `test_l3_critical_needs_opus`.
- AC5 (suíte e validações): `python -m pytest -q -p no:cacheprovider` rodado por mim: 2909 passed em 102,95 s (bate com `evidence/tests.txt`). `aifw validate --change delegation-verdict --json`: o único bloqueio é o gate `independent-review` (falta a linha `Resultado:`, que esta seção fecha); `build`, `lint` (ruff, "All checks passed"), `cli-docs`, `context-integrity`, `human-approval`, `manifest` e `project-map` passam. `ruff` não está no PATH do meu shell, então não repeti `ruff format --check`; confiei no gate `lint` e em `evidence/tests.txt`. Não reexecutei `aifw spec validate` e `spec analyze` isolados (a revisão 1 os rodou sem erro; o gate da mudança não os apontou).
- Teste alterado: `test_assessor_active.py` passou de "haiku é decisão do agente" para "haiku abaixo de L3 CRITICAL é negado" (consequência direta do ADR-0053); `test_audit_features.py` só ajusta o comentário. Conferido.
- Fecho das revisões anteriores: achado 1 da rodada 1 (falha de assess deixava a sessão presa) e achado 2 da rodada 2 (grep/commit apagando o veredito) estão corrigidos no código (`assessed_here`, `ASSESS_COMMAND` ancorado) e cobertos por `test_a_command_without_a_verdict_keeps_the_saved_one[*]` e `test_the_assess_command_is_recognized_at_the_start_of_a_line[*]`. O item 5 do ADR (wake atrasado) tem `test_a_wake_sent_before_the_request_neither_approves_nor_cancels`.

### Documentação e artefatos

- ADR-0053 presente, status aceita, com Decisão, Consequências e Rollback; reflete a regra final de `assessed_here` (item 2) e o item 5.
- `docs/claude-code.md`: linha UserPromptSubmit, novo bullet "Delegação e veredito" e bullet "Subagentes" ajustado; coerentes com o código (incluindo a regra "sem veredito, só nega se o avaliador puder responder").
- Skill: `templates/claude/skills/aifw-workflow/SKILL.md` e `.claude/skills/aifw-workflow/SKILL.md` têm a mesma frase nova; a cópia difere do template só pelo rodapé gerado (`aifw-version`/`aifw-sha256`).
- CHANGELOG: entrada em "Alterado" presente e exata.
- Spec: `specs/task-assessor.delta.yaml` com dois requisitos e três cenários, ligados em `traceability.yaml` a ADR, design e `evidence/tests.txt`. `tasks.yaml` lista os paths; a spec corrente só muda pelo spec sync do archive.

### Standards (principle-catalogs/engineering-principles.yaml)

- Coesão, nomes e efeitos: `delegation_gap`, `required_rank`, `save_verdict` e `assessed_here` são pequenos e de um propósito; a decisão (`delegation_gap`, só lê) fica separada do efeito (gravar o veredito). `AIFW_COMMAND` foi extraído e compartilhado por `REQUEST_APPROVAL` e `ASSESS_COMMAND` (DRY de conhecimento estável, sem mudar a regex anterior). Conforme.
- Erros (`clean-code-errors`): `assessed_here` engole qualquer exceção (`# noqa: BLE001` com motivo) e `user_prompt` só captura `OSError` ao gravar. Explícito e aceitável: a falha só deixa o guarda pedindo `aifw change assess`, coerente com guarda contra erro.
- Testes (`clean-code-tests`): os nomes dizem a regressão que pegam; os ramos de risco (falha, sucesso sem JSON, citação da pessoa, wake atrasado) estão cobertos. Conforme.
- Smells (juízo, não violação): `user_prompt` ganhou variáveis (`pending`, `task`, `sent`, `floor`, `late`) e está mais longa; `delegation_gap` faz import local de `assessment`, padrão que o arquivo já usa. Sem ação.

### Ressalvas (não reprovam)

1. Texto antigo ainda desatualizado, sem efeito no comportamento: `tests_python/test_open_items.py:29` ("The model table is the agent's call, L3 included (ADR-0037)", passa porque o avaliador está desligado em `tmp_path`) e `docs/routing.md:59` (diz "subir permitido, descer nunca; a escolha do modelo não pede confirmação", sem citar que o hook agora nega abaixo da cascata). Ajuste de texto para depois.
2. Limites já registrados pelo adversário e aceitos pela spec: formas de invocar `aifw` que a regex não reconhece (`py -3 -m aifw`, `uv run --project`, `time aifw`), `;` dentro de aspas, saída com texto depois do JSON mantendo o veredito anterior, chamadas paralelas de `aifw change assess` e `Agent` (PostToolUse é `async`) e `general-purpose` sem `model` passando. Em todos o efeito é negar uma vez e repetir, ou passar; nenhum trava a sessão.
3. `ruff format --check` e `aifw spec validate/analyze` isolados não foram rerodados por mim (ver AC5).

Resultado: aprovado com ressalvas
