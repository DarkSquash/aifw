# Revisão independente — cascade-new-roles

## Adversário

Esta é a 2ª rodada, de correção. Modelo: Claude (fallback); conversation_id: n/a. O `agy` não está instalado, então revisei sem o Neon e mantive a lente de segurança.

Escopo: só o que mudou desde a revisão anterior (`scratchpad/round2.diffdiff`), comparado com os achados A1–A5 de `evidence/independent-review-1.md`, com `proposal.md`, com os deltas `cascade-roles` e `claude-subagents` e com o `threat-model.md`. As sondas ficam fora do projeto, em `scratchpad/adv2/` (`plib.py`, `run.py`, `cmds.txt`). Elas chamam `analyze`, `handle` e `review_triggers` numa pasta temporária criada por `init`. Também rodei `validate_change` e `preview_sync` em modo só leitura, e `pytest` em `test_cascade_new_roles.py`, `test_reviewer_guardrails.py`, `test_role_subagents.py` e `test_cascade.py`, com 325 passando.

### Conferência dos achados anteriores

- **A1, corrigido.** O passo 2 de `docs/merger.md` agora procura o `change.yaml` nos arquivos do PR, tanto em `active/` quanto em `archive/<data>-<id>/`. Sem ele, lê a linha `AIFW:` do corpo do PR, e sem nenhum dos dois não mergeia. O passo 5 procura o `independent-review.md` na mesma pasta do `change.yaml`. A skill manda pôr a linha `AIFW:` em todo PR (`SKILL.md:68`). Assim, um PR L3 CRITICAL arquivado como o #44 passa a ter o `change.yaml` encontrado e é recusado.
- **A2, corrigido.** Pela sonda, `python/aifw/shell.py`, `src/authentication/service.py`, `src/authorization/policy.py` e `app/permissions.py` disparam `security`, e `docs/auth.md` continua sem disparar. `src/Author.tsx` também dispara pelo prefixo `auth`. É um falso positivo, mas no sentido seguro.
- **A3, corrigido.** O delta `claude-subagents.delta.yaml` altera REQ-SUBAGENTS-INSTALL (sete papéis, adversário em sonnet) e REQ-SUBAGENTS-REVIEWER-GUARD (quatro revisores, tester, `agy`). `validate_change` passa sem achados. `preview_sync` gera `claude-subagents` como `update`, e a statement nova entra no lugar da antiga. `README.md:38` e `docs/claude-code.md:157` passaram a dizer sete papéis.
- **A4, tratado por reclassificação.** Os três critérios sem evidência saíram de Acceptance e foram para "Verificação após a entrada em vigor". Eles ficam `planned` (TEST-NEON-LIVE, TEST-SECURITY-LOGIN, TEST-MERGER), e `migration.md` diz quem os roda e onde (PRAC-13, PRAC-15). Nada mais aparece como `passed` sem execução. Ressalva sobre a forma disso abaixo.
- **A5, corrigido.** A tabela do `threat-model.md` agora tem uma ameaça por linha, com a mitigação certa. As mitigações novas (flags do `agy`, `shell.py` e `auth*`, `archive/` e a linha `AIFW:`) batem com o código e com `docs/merger.md`.

### Liberações novas do hook

- `mkdir` do tester (`hooks.py`, `screens_mkdir`). A regex aceita um único caminho, sem `$`, crase, `;`, `&` ou `|`. O caminho é resolvido antes de casar com `.aifw/changes/active/<id>/evidence/screens`. A sonda e os testes negam `../`, o `&& touch`, a pasta `evidence` sem `screens`, outro destino e outro revisor.
- `npx` do tester. O filtro só tira as requisições `install` cujo pacote está em `TESTER_PACKAGES`. Pela sonda, `npm install -D playwright`, `npm i playwright`, `pnpm add -D @playwright/cli`, `yarn add playwright`, `npm install -g playwright-cli`, `npx -p playwright-cli cowsay` e `npx --package=playwright-cli cowsay` continuam negados ao tester, porque a requisição sai sem `package`. Já `npx playwright-cli ...` e `npx playwright ...` deixam de ser negados e caem na regra comum de `npx`, que pede confirmação.
- Flags do `agy`. `-m` e `-m=` contam como modo, e `--yolo`, `--dangerously-skip-permissions`, `--approval-mode` (com qualquer valor), `--accept-edits`, `--auto` e `--auto-edit` derrubam o modo plano. Se uma dessas flags na verdade não existir, o efeito é só negar a mais. Um prompt entre aspas forma um token só e não dispara as flags.

### Achados

Nenhum achado provado nesta rodada.

### Ressalvas (sem prova, não reprovam)

- **Proposal alterado depois da aprovação L3.** O `approval.md` é de 14:28:05Z (11:28 local), e o `proposal.md`, com Acceptance reduzido, foi gravado às 12:00 local. Nenhuma regra do projeto invalida a aprovação quando o texto muda, então não reprovo. Mas tirar três critérios de aceitação é uma decisão de escopo que vale confirmar com a pessoa. A justificativa de que "dependem do `agy`" também não vale para o caso do login: o `aifw-security` tem fallback Claude (sonnet, que sobe para opus) e poderia rodar num repositório descartável depois de `aifw claude enable` e de uma sessão nova.
- **`TESTER_PACKAGES` cobre mais do que a spec.** A spec (delta `claude-subagents`, SCN-SUBAGENTS-REVIEWER-GUARD) fala de `npx playwright-cli`, mas o código também libera o pacote `playwright` inteiro. Assim, `npx playwright codegen -o python/aifw/hooks.py`, `npx playwright test --update-snapshots` e `npx playwright install --with-deps` deixam de ser negados ao tester e passam a pedir confirmação. A pessoa ainda vê o comando, então o risco é baixo. Só `playwright-cli` e `@playwright/cli` bastariam, a menos que a skill use `npx playwright cli`, o que não verifiquei.
- **Ordem do nível no Merger.** `metadata.level` é o risco, e a complexidade L3 com risco L2 também dá L3 CRITICAL (`RISK_LEVEL["L2"] == "CRITICAL"`). Com `change.yaml` de `level: L2`, o passo 2 não lê a linha `AIFW:`. O passo 3 ainda pega o caso pelo item "o PR ... dizendo L3 CRITICAL", desde que a linha `AIFW: L3 CRITICAL` esteja no corpo do PR. Seria mais seguro mandar ler sempre a linha `AIFW:` e recusar se qualquer das duas fontes indicar L3 CRITICAL.
- **`mkdir` com letra trocada no POSIX.** `.lower()` faz `mkdir -p .AIFW/changes/active/x/evidence/screens` passar. Num sistema sensível a maiúsculas, isso cria uma pasta vazia `.AIFW/` fora do lugar. O efeito é inofensivo.
- **`npx playwright-cli` sempre pede confirmação.** Fora de `trustedPackages`, cada chamada do tester pergunta à pessoa. A regra é a mesma do agente principal, mas pesa no uso. Se a intenção é rodar sem perguntar, o caminho é pôr o pacote em `trustedPackages`, e isso é decisão da pessoa.
- Não verifiquei se as issues PRAC-13 e PRAC-15 existem na Multica, porque a CLI depende do túnel.

## QA

Perfil de revisão: completo (L3 CRITICAL, o adversário rodou). Fiz também o eixo Standards; o eixo Spec ficou com o adversário.

### Gates e suíte (rodados por mim no worktree)

- `python -m pytest -q`: 1437 passed (120,9 s). Bate com `evidence/tests.txt`.
- `python -m ruff check python tests_python`: sem achados. `python -m ruff format --check`: 58 arquivos já formatados.
- `PYTHONPATH=python python -m aifw validate --change cascade-new-roles`: `missingArtifacts` vazio; passam build, cli-docs, context-integrity, human-approval, lint, manifest, project-map, secret-scan, tests e typecheck. Dois gates falham:
  - `independent-review`: só porque o arquivo ainda não tinha a linha `Resultado:`; ela entra no fim desta seção.
  - `session-conformance` (hard, L2/L3, `aifw runs show --session latest`): falha com o achado "a turn ended with unverified code despite the Stop warning" (assessment.py, hooks.py, shell.py, test_cascade_new_roles.py), `failedVerifications: 4`, e a nota "code changed after the last successful verification: assessment.py, shell.py". É registro do histórico da sessão do orquestrador, não defeito do diff. Não dá para corrigi-lo editando o projeto, e rodar a suíte de novo não o apaga. Quem fecha a mudança precisa decidir como tratá-lo (validar numa sessão limpa ou registrar o impasse). Não o escondo nem o aprovo.

### Critérios de aceitação do proposal

| Critério | Evidência |
| --- | --- |
| Sem `agy`, o adversário devolve "Neon indisponível" sem `Resultado:` | `test_wrapper_without_agy_is_unavailable` (adversary e security) em `tests_python/test_cascade_new_roles.py`; seção "Neon indisponível" nos dois templates |
| `aifw-security` roda só nos gatilhos | `# SCN-ROLES-SECURITY-TRIGGER` em `test_cascade_new_roles.py` (hooks.py e shell.py disparam, docs não); `review_triggers` e `review_extras` em `python/aifw/assessment.py` |
| `aifw-tester` grava print por tela; sem UI não é chamado | `templates/claude/agents/aifw-tester.md`; gatilho `ui` (`UI_FILE`) em `assessment.py`; `evidence/screens/` na regra do hook. "Ao menos um print por tela" é instrução do prompt: nenhum teste sobe um app, a execução real é de uso |
| Hook trata security e tester como revisores; `agy --mode plan` é leitura | `# SCN-ROLES-TESTER-GUARD and SCN-ROLES-AGY-PLAN` em `test_cascade_new_roles.py`; `test_reviewer_guardrails.py` e `test_role_subagents.py` atualizados e verdes |
| Suíte e `aifw validate` verdes | Suíte, ruff e gates acima; `validate` fica `blocked` por `session-conformance` e, até esta linha, por `independent-review` |

### Cenários da spec

- `cascade-roles.delta.yaml`: SCN-ROLES-NEON-OK e SCN-ROLES-NEON-DOWN (dublê de `agy` na fixture `stand_in`), SCN-ROLES-SECURITY-TRIGGER, SCN-ROLES-TESTER-GUARD e SCN-ROLES-AGY-PLAN têm teste que roda e ligam a `TEST-CASCADE-NEW-ROLES` na rastreabilidade. SCN-ROLES-SECURITY-LOGIN, SCN-ROLES-MERGER-L2 e SCN-ROLES-MERGER-L3C não têm execução e ficam `planned`.
- `claude-subagents.delta.yaml`: REQ-SUBAGENTS-INSTALL e REQ-SUBAGENTS-REVIEWER-GUARD alterados (sete papéis, quatro revisores, tester, `agy`); testes de `test_role_subagents.py` e `test_reviewer_guardrails.py` verdes.

### Os três critérios movidos para "Verificação após a entrada em vigor"

- Explícitos: seção própria em `proposal.md` e em `migration.md`, com quem roda e onde registrar (PRAC-13 para Neon real e login, PRAC-15 para o Merger).
- Não marcados como passed: em `traceability.yaml`, `TEST-SECURITY-LOGIN`, `TEST-MERGER` e `TEST-NEON-LIVE` estão `planned` e sem `path`. SCN-ROLES-NEON-OK aponta para o teste do dublê (passed) e para `TEST-NEON-LIVE` (planned). `validate` não acusa artefato faltando.
- Coerência: proposal, traceability e migration citam os mesmos três itens e os mesmos cenários. Não achei divergência.

### Documentação e artefatos derivados

CHANGELOG (entrada ADR-0069), `README.md` (sete papéis), `docs/claude-code.md`, `docs/routing.md`, `docs/merger.md` (novo), ADR-0069 (accepted, L3), skill `aifw-workflow`, `aifw.yaml` e `schemas/project-manifest.schema.json` (`review.externalModel`), `threat-model.md`, `design.md`, `migration.md` e `tasks.yaml` (todas `done`) estão atualizados e coerentes com o código. O ADR-0069 descreve o Merger com `archive/` e a linha `AIFW:`, como o `docs/merger.md`.

### Standards (feito por mim, sem subagente)

Sem violação de padrão documentado. O código novo de `assessment.py` segue o estilo do arquivo (funções pequenas, docstring de uma linha, `# fmt: skip` na tabela que o ruff reflowaria). Juízo, não violação: `SENSITIVE_CODE` é um regex largo (`token`, `fetch(`, `hashlib`) e pede o security em muito diff; o ADR-0069 assume isso ("prefere chamar o security demais").

### Ressalvas (não reprovam)

- **Proposal mudou depois da aprovação L3.** `approval.md` é de 14:28:05Z; o `proposal.md` perdeu três critérios de Acceptance depois disso. Relato sem reprovar: proposal, traceability e migration são coerentes entre si. A pessoa deve confirmar a redução de escopo. Concordo com o adversário que o caso do login poderia rodar no fallback Claude.
- **Gate `session-conformance` falho**, descrito acima; vem do histórico da sessão, não do diff.
- As ressalvas do adversário seguem valendo: `TESTER_PACKAGES` libera `npx playwright ...` além de `playwright-cli`; o Merger só lê a linha `AIFW:` quando falta o `change.yaml`; `npx playwright-cli` do tester sempre pede confirmação; `mkdir` com caixa trocada no POSIX é inofensivo.
- Não verifiquei a existência de PRAC-13 e PRAC-15 na Multica, nem o `agy` real (não instalado). É a verificação pós-merge.

Resultado: aprovado com ressalvas
