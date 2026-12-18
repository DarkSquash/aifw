# Revisão independente — cascade-new-roles

## Adversário

Modelo: Claude (fallback); conversation_id: n/a. O `agy` não está instalado nesta máquina, então a revisão foi feita sem o Neon, a pedido do orquestrador. Inclui a lente de segurança, porque o `aifw-security` ainda não existe nesta sessão e o diff toca o hook.

Escopo: o diff da change (`scratchpad/cascade.diff`, 31 arquivos) contra `proposal.md` (Scope e Acceptance), `specs/cascade-roles.delta.yaml`, `design.md` e `threat-model.md`. Montei sondas fora do projeto (`scratchpad/adv/probe_shell.py`, `probe_hook.py`, `probe_triggers.py`) que importam `aifw` do worktree e chamam `analyze`, `handle` e `review_triggers`. Também conferi o histórico de PRs mergeados e as specs aceitas em `.aifw/specs/current/`.

### Achados

**A1 (alta). O Merger trata como L0/L1 e mergeia um PR L3 CRITICAL já arquivado.** `docs/merger.md:12-13,15`.
- Spec: REQ-ROLES-MERGER ("deve devolver ao usuário todo PR L3 CRITICAL sem mergear"), SCN-ROLES-MERGER-L3C, proposal Scope 4 e Non-goals ("merge em L3 CRITICAL" fora), e a linha "Merger lê o nível no `change.yaml` do PR e recusa L3 CRITICAL" do threat-model.
- Cenário: o passo 2 manda ler `.aifw/changes/active/<id>/change.yaml?ref=<head>` e diz "Sem `change.yaml` no diff, a mudança é L0 ou L1". Só que o fluxo arquiva a mudança antes do PR (skill, linha do `spec archive`). Os PRs chegam com a pasta em `.aifw/changes/archive/<data>-<id>/`, e nada fica em `active/`. Com um PR L3 CRITICAL assim, o `gh api .../active/<id>/change.yaml` dá 404, a instrução classifica o PR como L0/L1, o passo 3 não dispara e o passo 4 manda mergear com checks verdes. O passo 5 também pula a conferência do `independent-review.md`, porque ela só vale "quando a mudança tem pasta".
- Evidência: `git show --stat f780ace` (PR #44, o último merge na main) traz `.aifw/changes/archive/2026-12-16-headroom-proxy/change.yaml` e nenhum arquivo em `.aifw/changes/active/`. `ls .aifw/changes/archive` mostra a mesma coisa nas 36 mudanças anteriores.
- Correção sugerida: procurar o `change.yaml` nos `files` do PR, tanto em `active/` quanto em `archive/`. Na ausência dele, tratar como dúvida e não como L0/L1 quando o diff tiver `.aifw/changes/`.

**A2 (média). O gatilho do `aifw-security` não pega diff no classificador de comandos do hook nem em auth com nome longo.** `python/aifw/assessment.py:181-187` (`SENSITIVE_FILES`, `SENSITIVE_WORDS`), `review_triggers`.
- Spec: REQ-ROLES-SECURITY: "O avaliador deve pedi-lo ... quando ... o diff toca código sensível (auth, ..., hook ou permissões)". O próprio `aifw-security.md` define o hook como "`python/aifw/hooks.py`, `python/aifw/shell.py`".
- Cenário 1: um diff L2 SAFE só em `python/aifw/shell.py` que afrouxa o hook (`rm` passa a `read-only`), ou o próprio trecho do `agy` desta change. Saída: `review_triggers(["python/aifw/shell.py"], <linhas>) == {'security': [], 'ui': []}`. O piso do diff também não sobe o nível: `AUTH_PATH` e `CONTROL_PATH` não casam e `classify_change` dá `L1` (SAFE). Resultado: nenhum `aifw-security`, e `review_extras('SAFE', ...)` volta vazio.
- Cenário 2: `src/authentication/service.py` e `src/authorization/policy.py` (`if user.role != "admin": raise Forbidden()`), sem palavra-chave no conteúdo, dão `security: []`. A lista casa só a palavra inteira `auth`, e o piso (`AUTH_PATH`) também não casa `authentication`, então o caso fica em SAFE sem revisor de segurança. O mesmo vale para `app/permissions.py` em projeto alheio. Ali o piso salva (touchesAuth → L2 → CRITICAL), mas o gatilho em si não casa.
- Evidência: saída de `scratchpad/adv/probe_triggers.py` e do `python -I -c` sobre `AUTH_PATH`/`classify_change` (shell.py → L1, permissions.py → L2, authentication → L1).

**A3 (média). Spec aceita, docs e README seguem com cinco papéis e o adversário em Opus.** Proposal Scope 5 ("docs ... refletem os papéis novos"). A tarefa TASK-DOCS se diz "Skill, docs, CHANGELOG, ADR-0069 e spec de subagentes" e está `done`.
- `.aifw/specs/current/claude-subagents.yaml:57` (REQ-SUBAGENTS-INSTALL): "deve instalar ... os cinco subagentes ... aifw-adversary (opus, high)". O código e `test_enable_installs_the_seven_roles` agora exigem sete papéis e o adversário em sonnet.
- `.aifw/specs/current/claude-subagents.yaml:126` (REQ-SUBAGENTS-REVIEWER-GUARD): os revisores são só "aifw-adversary, aifw-qa", sem `evidence/screens/` nem o `agy`.
- O delta só adiciona a capability `cascade-roles` (`modified: []`). Depois do `spec archive`, a spec aceita `claude-subagents` contradiz o código, e `aifw spec analyze` e os revisores medem contra o contrato errado: é o problema que o ADR-0050 corrigiu.
- `docs/claude-code.md:157` ainda diz "instala cinco subagentes", logo acima da tabela que agora tem sete, e `README.md:38` diz "cinco papéis".

**A4 (média). Critérios de aceitação sem evidência, com as tarefas marcadas `done`.** Proposal Acceptance: o criterio 1 (Neon logado registra modelo e `conversation_id`), o 4 (login com as duas falhas plantadas e security reprovando) e o 7 (o Merger mergeia um L2 e recusa um L3 CRITICAL).
- `traceability.yaml` tem `TEST-SECURITY-LOGIN` e `TEST-MERGER` com `status: planned`, ligados a SCN-ROLES-SECURITY-LOGIN e SCN-ROLES-MERGER-L2/L3C, e `evidence/` só tem `tests.txt`.
- `tasks.yaml` marca TASK-NEON, TASK-TESTER e TASK-MERGER como `done`.
- SCN-ROLES-NEON-OK é "verificado" por um dublê do `agy` que só confere o comando do template. Nada prova que o subagente escreve modelo e `conversation_id` no arquivo. O caso do login dá para rodar já, no fallback Claude.

**A5 (baixa). A tabela do threat-model está corrompida.** `.aifw/changes/active/cascade-new-roles/threat-model.md:10-13`.
- A linha 10 ("Merger mergeando L3 CRITICAL") tem como mitigação o texto da linha de brecha de segurança.
- A mitigação real do Merger virou a linha 11, sem as colunas de ameaça e lugar.
- A linha 12 ("Commit sem assinatura") repete o texto da brecha de segurança, e a linha 13 traz "Merger" como ameaça.
- L3 exige o threat-model, e ele não diz qual mitigação vale para qual ameaça.

### Ressalvas (sem prova, não reprovam)

- `agy`, outras flags. `analyze` classifica como `external-read` os comandos `agy -p x -m agent --mode plan`, `agy -p x --mode plan --dangerously-skip-permissions`, `--yolo` e `--approval-mode yolo`. Não deu para verificar se o `agy` tem `-m` como atalho de `--mode`, nem se alguma dessas flags dá escrita em modo plano: o `agy` não está instalado e não consultei a documentação. `--mode plan --mode=agent` e `--mode plan --mode agent` são negados, e `--mode plan --mode plan` passa como leitura, o que está certo. Uma lista de flags proibidas, como a `CLAUDE_PRINT_BLOCKERS`, fecharia isso se as flags existirem.
- O tester pode gravar prints na pasta de outra change. O hook não deixa ele gravar `.aifw/changes/active/OUTRA/evidence/screens/a.png`, mas é a mesma folga que o `REVIEW_FILE` já tinha. A travessia está coberta: `screens/../../tests.txt` e `screens/../../../../../python/a.py` são negados porque o caminho é resolvido antes da regex.
- O tester depende do `playwright-cli` instalado globalmente. `playwright-cli screenshot ...` passa como programa desconhecido, mas `npx playwright-cli ...`, que a skill também permite, cai em `install` e é negado, e `mkdir -p .../evidence/screens` também é negado. Não verifiquei se o `playwright-cli` cria a pasta sozinho.
- Mapeamento de nível no Merger. "`metadata.level: L3` é L3 CRITICAL" mistura risco e complexidade: `RISK_LEVEL` leva L2 a CRITICAL, e o histórico tem `change.yaml` L2 revisado como L2 CRITICAL. Não consegui provar se uma L3 complexidade com risco L2 aparece com `level: L2`.
- `requirements.txt` e outros manifestos `.txt` contam como doc em `DOC_FILE`, então dependência nova não dispara o security. O checklist cobre dependências, mas a lista de gatilhos da spec não as cita.
- `UI_FILE` casa `(^|/)screens/`, então os prints do tester em `.aifw/changes/active/<id>/evidence/screens/` disparam o tester de novo na rodada de correção, mesmo que a correção não toque UI.
- `FREE_AGENTS` agora inclui os quatro revisores. Chamar `aifw-security` ou `aifw-tester` com `model: haiku` passa pela guarda de delegação, como já acontecia com o adversário e o QA. Não é regressão.
- O passo do invólucro que manda o `agy` ler um pacote fora do workspace em modo plano não foi verificado, porque o `agy` está ausente. O invólucro precisa gravar o pacote com a ferramenta Write: `cat > /tmp/x <<EOF` pelo Bash é negado a revisor (o hook negou isso nesta revisão).

Resultado: reprovado
