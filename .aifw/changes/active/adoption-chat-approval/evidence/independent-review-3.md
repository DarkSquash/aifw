# Revisão independente: adoption-chat-approval (HEAD 2ae7396, contra origin/main 835f8bb)

## Security

Rodada 1 provou a tomada de posse do pedido do intake por `--help` ou citação do comando em outra sessão (média); corrigido, e a rodada 2 não provou achado novo.
A ressalva da rodada 2 (dono do pedido ficava no disco quando o pedido falhava) foi corrigida em 2ae7396. Detalhe em `evidence/independent-review-1.md` e `-2.md`.

## Adversário

Rodada 1 provou seis achados e a rodada 2 deixou um (`go.mod` com `module` sem caminho), corrigido em 2ae7396.
A rodada 3 não teve achado e está em `evidence/adversary-round-3.md`, com duas ressalvas não executadas (`module ""` ainda recebe o comando; erro de disco ao gravar não apaga o pedido anterior).

## QA

Revisor do eixo Standards e da conferência; o eixo Spec é do adversário.

### Critérios e cenários

| Item | Prova (`tests_python/`) |
| --- | --- |
| Critério 1, SCN-AIFW-INTAKE-CHAT-YES | `test_intake_chat_approval.py`: `test_one_yes_completes_the_intake` (novo e existente), `test_an_approved_charter_asks_only_for_the_adoption` |
| Critério 2, SCN-AIFW-INTAKE-CHAT-NOT-READY | `test_not_ready_leaves_no_request` (Charter, seção vazia, conferência ausente, antiga e reprovada, descoberta não aplicada), `test_with_nothing_to_approve_it_fails`, `test_a_missing_discovery_candidate_fails_the_request` |
| Critério 3, SCN-AIFW-INTAKE-CHAT-OTHER | `test_the_session_is_frozen_while_waiting`, `test_what_is_not_the_persons_reply_leaves_it_waiting`, `test_a_reply_that_does_not_approve_cancels_it` |
| Critério 4, SCN-AIFW-INTAKE-CHAT-CHANGED | `test_a_file_changed_after_the_request_approves_nothing`, `test_a_file_that_cannot_be_read_reaches_the_person` |
| Critério 5, SCN-AIFW-INIT-TESTS-GATE | `test_open_items.py`: `test_init_fills_the_tests_gate_from_the_stack`; o caminho `--existing` foi conferido na simulação abaixo (Node com pnpm) |
| Critério 6 | `test_the_terminal_commands_stay_the_persons` |

Executado nesta revisão: 13 arquivos de teste ligados à mudança, 4 workers, 498 passaram; `ruff check` limpo; `map check` atual.

### Comando, mensagens e textos

- A skill manda procurar o aviso de aprovação registrada: o hook emite `AIFW: aprovação do intake registrada a partir da mensagem da pessoa (...)` (`python/aifw/hooks.py`), visto também na simulação.
- Skill `/aifw`, `intake-impasse.md`, `SKILL.md`, docs, README, HOW_TO_USE, ADR-0102, CHANGELOG (com "Atenção ao atualizar") e migrations batem com o comando e com as mensagens.

### Usuário seguindo a skill

Simulação com `aifw` e `aifw-hook` reais em diretório temporário, por um teste pytest fora do projeto: `init`, `claude enable --no-graphify`, (existente: `adopt analyze --write`, `adopt apply`), `intake set`, mapa, conferência gravada à mão, `request-approval`, sessão congelada, "sim". Projeto novo e existente chegam a `complete: true` e `map check` atual. Sem beco sem saída. A delegação ao `aifw-qa` não foi simulada.

### Tamanho e portabilidade

`SKILL.md` tem 11.477 caracteres no template (limite 11.700; instalado até 12.000, `test_skill_references.py` passou). Nenhum caminho nem passo exclusivo do repositório do aifw nas linhas acrescentadas aos templates.

### Textos em vigor (busca no projeto todo)

Termos: `adopt approve`, `intake approve`, "terminal da pessoa", `request-approval`, `approval-request`, aprovação junto de Charter, intake e adoção, "gates saem", "sem comando", "sem profile", scaffold, "nova sessão", ordem do intake.

**Achado (reprova, único):** `docs/decisions/ADR-0060-remove-unused-profiles.md:30`, ADR aceito e não emendado neste ponto, diz "Projetos Web e Flutter novos entram sem flag de stack; os gates saem do intake." A mudança o contradiz: o `init` agora preenche o gate `tests` pela stack (ADR-0102, item 4; `python/aifw/workspace.py`, `tests_command`), e em projeto sem stack na raiz a skill manda configurá-lo na mudança que cria os primeiros testes (`intake-impasse.md`), não no intake. A própria mudança trocou essa frase em `HOW_TO_USE.md` e `docs/cli.md`. Correção: uma linha "Emenda: ADR-0102 ..." no cabeçalho do ADR-0060.

Sem outro trecho falso: as specs atuais que citam `intake approve` continuam válidas (o comando e a conferência seguem), e `projects-instructions.md` não muda de sentido.

### Ressalvas

- `templates/claude/skills/aifw/SKILL.md:43`, "A partir dela valem o hook...": o pedido pelo chat conta com o hook já ativo na sessão do `/aifw` (design.md, Context). A frase não nega isso, mas convida a essa leitura.
- `docs/claude-code.md`, linha do Stop: "enquanto o plano espera" vale agora também para o intake.
- A `/aifw` deixou de perguntar `human:<nome>`; no caminho de reserva o agente terá de perguntar o nome.
- Não verificado, e anterior a esta mudança (ADR-0101): se o `aifw-qa` criado pelo `enable` no meio da sessão já pode ser chamado nela.
- Standards, juízo (smells): o pedido de plano é reconhecido por regex (`REQUEST_APPROVAL`) e o do intake por `runs_intake_request` (possível duplicação); `tests_command` repete parte da detecção de stack de `discovery.py`; em `record_chat_approval`, `change_id` também guarda `@intake` (nome enganoso); o arquivo do pedido do intake mora em `specs.py` por causa do ciclo de imports. Nenhuma violação dura de padrão documentado.
- Não rodados: `aifw validate` e a suíte inteira (a sessão principal roda depois); `generate_cli_reference.py --check` foi negado pelo hook ao revisor e fica com o gate `cli-docs`.

Resultado: reprovado
