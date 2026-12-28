# Revisão independente: adoption-chat-approval (HEAD 4825d77, contra origin/main 002de22)

## Security

Rodada 1 provou a tomada de posse do pedido do intake por `--help` ou citação do comando em outra sessão (média); corrigido, e a rodada 2 não provou achado novo.
A ressalva da rodada 2 (dono do pedido ficava no disco quando o pedido falhava) foi corrigida em 2ae7396. Detalhe em `evidence/independent-review-1.md` e `-2.md`.

## Adversário

Rodada 1 provou seis achados e a rodada 2 deixou um (`go.mod` com `module` sem caminho), corrigido em 2ae7396.
A rodada 3 não teve achado e está em `evidence/adversary-round-3.md`, com duas ressalvas não executadas (`module ""` ainda recebe o comando; erro de disco ao gravar não apaga o pedido anterior).

## QA

Revisor do eixo Standards e da conferência; o eixo Spec é do adversário. A passagem sobre 2ae7396 está em `evidence/independent-review-3.md`; esta confere as correções (bc6e9a4) e o merge da `main` com o PR 93 (4825d77).

### Critérios e cenários

| Item | Prova (`tests_python/`) |
| --- | --- |
| Critério 1, SCN-AIFW-INTAKE-CHAT-YES | `test_intake_chat_approval.py`: `test_one_yes_completes_the_intake` (novo e existente), `test_an_approved_charter_asks_only_for_the_adoption` |
| Critério 2, SCN-AIFW-INTAKE-CHAT-NOT-READY | `test_not_ready_leaves_no_request` (Charter, seção vazia, conferência ausente, antiga e reprovada, descoberta não aplicada), `test_with_nothing_to_approve_it_fails`, `test_a_missing_discovery_candidate_fails_the_request` |
| Critério 3, SCN-AIFW-INTAKE-CHAT-OTHER | `test_the_session_is_frozen_while_waiting`, `test_what_is_not_the_persons_reply_leaves_it_waiting`, `test_a_reply_that_does_not_approve_cancels_it` |
| Critério 4, SCN-AIFW-INTAKE-CHAT-CHANGED | `test_a_file_changed_after_the_request_approves_nothing`, `test_a_file_that_cannot_be_read_reaches_the_person` |
| Critério 5, SCN-AIFW-INIT-TESTS-GATE | `test_open_items.py`: `test_init_fills_the_tests_gate_from_the_stack`; `--existing` conferido na simulação (Node com pnpm) |
| Critério 6 | `test_the_terminal_commands_stay_the_persons` |

Depois do merge: `test_intake_chat_approval.py`, `test_open_items.py` e `test_skill_references.py`, 118 passaram. A sessão principal informa 1009 testes de hook, intake e aprovação passando. Antes do merge: 13 arquivos, 498 passaram, `ruff check` limpo e `map check` atual.

### Correções dos achados anteriores

- Achado que reprovava (ADR-0060): corrigido, a linha "Emenda" no cabeçalho aponta o ADR-0102 e diz que a frase não vale para o gate `tests`.
- `docs/claude-code.md`, linha do Stop: "o plano ou o intake", como faz `awaiting_reply` em `hook_session.py`.
- `/aifw`, "Ao terminar": a nova sessão passa a garantir o carregamento, sem sugerir que o hook ainda não vale.
- Nome da reserva: `intake-impasse.md` manda usar o `git config user.name` com hífen no lugar de espaço, a mesma regra de `person()` em `specs.py`.

### Merge com o PR 93

Os três conflitos mantêm os dois lados (`git show --remerge-diff 4825d77`): as duas entradas do CHANGELOG; na tabela do README, "código opaco (`python -c`, scripts)" sem "se o projeto liberar", da `main`, e "Charter, mapa e adoção (um "sim" no chat para os três)", desta mudança; em `test_open_items.py`, `initialize_project` e `pre`. As duas seções de `docs/migrations.md` e as duas emendas do ADR-0037 também estão lá.

Nenhum texto desta mudança ficou falso com o PR 93: as linhas acrescentadas não citam `opaqueCode`, `changeScope`, código opaco nem `paths` do plano.

### Texto, usuário e portabilidade

- Comando, mensagens do hook e textos batem; o aviso que a skill manda procurar é o que o hook emite.
- Simulação com `aifw` e `aifw-hook` reais (antes do merge), projeto novo e existente: `request-approval`, sessão congelada, "sim", `complete: true`. Sem beco sem saída; a delegação ao `aifw-qa` não foi simulada.
- `SKILL.md` com 11.463 caracteres (limite 11.700 no template). Nenhum caminho nem passo exclusivo do repositório do aifw nas cópias.
- Termos procurados no projeto todo: `adopt approve`, `intake approve`, "terminal da pessoa", `request-approval`, `approval-request`, aprovação junto de Charter, intake e adoção, "gates saem", "sem comando", "sem profile", scaffold, "nova sessão", ordem do intake, `opaqueCode`, `changeScope`.

### Ressalvas

- Security e adversário rodaram antes do merge do PR 93, que mudou o hook; a interação foi coberta só pelos testes.
- Não verificado, e anterior a esta mudança (ADR-0101): se o `aifw-qa` criado pelo `enable` no meio da sessão `/aifw` já pode ser chamado nela.
- Standards, juízo (smells): pedido de plano reconhecido por regex (`REQUEST_APPROVAL`) e o do intake por `runs_intake_request` (possível duplicação); `tests_command` repete parte da detecção de stack de `discovery.py`; em `record_chat_approval`, `change_id` também guarda `@intake`. Nenhuma violação dura de padrão documentado.
- Não rodados: `aifw validate` e a suíte inteira (a sessão principal roda depois).

Resultado: aprovado com ressalvas
