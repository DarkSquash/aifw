# Revisão independente — intake-documents

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 96d17fb6-a5db-4708-932a-05250bb80df9

**Escopo (rodada 2):** diff desde a revisão anterior, contra os dois achados provados de `evidence/independent-review-1.md`, e o que a correção poderia quebrar. A suíte completa não foi executada; rodei só `tests_python/test_intake_documents.py` (21 passaram).

**Achados anteriores**

1. **`spec archive` não citava cada bloqueio: corrigido.** `archive_change` passa `blocker_details(validation, analysis, plan)` ao `require`, e a CLI imprime cada item. `test_archive_shows_each_blocker` passou: o archive saiu com 2 e citou código, mensagem e id uma só vez.
2. **CHANGELOG e migração omitiam `aifw claude install`: corrigido.** As duas entradas do CHANGELOG e o passo 2 de `docs/migrations.md` pedem `claude install` e `claude enable`.

**Achados novos:** nenhum provado. A validação nova de `documents[].path` recusa caminho em branco, absoluto, com letra de unidade, UNC e `..\` (testes passaram no Windows; POSIX não executado), sem import circular. A frase nova de `docs/quality-gates.md` bate com `evaluate_quality_gates`.

**Ressalvas**

- `python/aifw/intake.py`: `require_relative` converte `\` em `/` só para a checagem, e o Charter grava o `path` como veio. `docs\openapi.yaml` gravado no Windows deve sair como ausente no gate em Linux. Já era assim antes da correção; não verificado em POSIX.
- `test_archive_shows_each_blocker` usa um achado que só o `analyze` gera, então não exercita a deduplicação entre `validate` e `plan`. O código deduplica (lido, não executado para esse caso).
- A docstring de `documents_result` ainda diz "never a failure to validate", o que só vale com `enforcement: audit`.

## QA

**Achados provados (reprovam)**

1. **Número de ADR já usado na `main`.** A `origin/main` avançou para `020eb48` (PRAC-52, PR #73), que traz `docs/decisions/ADR-0087-session-resolves-conflict.md`; esta mudança cria `docs/decisions/ADR-0087-intake-documents.md`. Depois do merge haveria dois ADR-0087, e os textos "ADR-0087" da `main` apontam para a outra decisão. Renumerar para ADR-0088 e ajustar as citações: o arquivo, `CHANGELOG.md:9` e `:16` (linhas do diff; 7 e 14 no arquivo), `docs/migrations.md`, os status dos ADR-0023, 0043, 0048, 0057 e 0076, `design.md`, `tasks.yaml`, `traceability.yaml` e `specs/task-assessor.delta.yaml`. A branch está um commit atrás; `CHANGELOG.md` e `aifw-workflow/SKILL.md` mudaram nos dois lados.
2. **`CHANGELOG.md`, "Não lançado", textos que o corte tornou falsos.** Linha 41: "`criticalDemoted` fica." Linha 48, em "Atenção ao atualizar": "`assess verdict --value` só aceita os caminhos (`L2-SAFE` etc.)" e `assess report/verdict --feature` só com `tasks`. Os dois comandos e a métrica saíram (linha 14 do próprio arquivo), e as duas notas sairiam na mesma versão.
3. **`docs/decisions/ADR-0031-automatic-task-assessment.md:25`** (accepted, sem emenda): "O veredito da pessoa serve para marcá-los." Não há mais como registrar veredito (`assess verdict` saiu). O ADR não está no "Revê" nem tem status anotado.
4. **`README.md:121`:** `templates/         ADR, spec, plano, contratos e operações`. O único modelo de plano (`templates/technical-plan.md`) foi apagado.

**Critérios de aceitação e cenários**

| Critério / cenário | Evidência |
|---|---|
| Sem `documents` o intake não fica pronto e pergunta; `[]` responde (SCN-...-ASK) | `tests_python/test_intake_documents.py::test_intake_asks_for_documents_with_the_files_found` |
| Lista válida responde | Nenhum teste grava lista não vazia por `set_charter_field` (ressalva). Executado nesta revisão, com `write_yaml` anulado: `openapi` + `runbook` aceitos, `ready` `True`, sem perguntas |
| Id desconhecido ou repetido, sem `path`, fora do projeto (SCN-...-INVALID) | `test_invalid_documents_are_refused_without_writing` (12 casos) |
| Charter aprovado antes continua aprovado (SCN-...-LEGACY) | `test_a_charter_approved_before_documents_stays_approved` |
| `found` com `docs/openapi.yaml` e `.storybook/main.ts` | `test_intake_asks_for_documents_with_the_files_found` |
| Gate avisa sem bloquear, passa com o arquivo; sem o gate nada muda (SCN-AIFW-DOCUMENTS-GATE) | `test_missing_documents_warn_without_blocking` (scaffold e python), `test_a_project_without_the_gate_does_not_change` |
| `template list` com os 12 nomes | `test_only_the_used_templates_remain` |
| `assess report` e `verdict` falham com erro de uso; o pedido recebe o caminho (SCN-ASSESSOR-TASKS-ONLY) | `tests_python/test_cuts_assessor.py::test_assess_report_and_verdict_are_gone`, `test_the_three_commands_never_call_the_service` |
| `decisions` no manifesto continua válido (SCN-ASSESSOR-LEGACY-DECISIONS) | `tests_python/test_assessment_legacy_decisions.py` |
| `ready` e `archive` citam cada bloqueio e saem com 2 (SCN-AIFW-READY-MESSAGES) | `test_ready_shows_each_blocker`, `test_archive_shows_each_blocker` |
| Suíte, lint, formato, `generate_cli_reference.py --check`, build | Gates abaixo; `ruff format --check python tests_python scripts`: 91 arquivos já formatados |

**Gates** (`uv run --no-sync python -m aifw validate --change intake-documents`, saída 2): `build`, `cli-docs`, `context-integrity`, `lint`, `manifest`, `project-map`, `secret-scan`, `session-conformance`, `tests` e `typecheck` em `pass`, sem warnings. Único blocker: `independent-review`, que ainda não tinha a linha `Resultado:`. Com "reprovado" ele segue bloqueando.

**Textos em vigor: termos procurados**

- `assess report`, `assess verdict`, `report|verdict`, `criticalDemoted`, veredito/verdict, `record_verdicts`, `render_report`, "relatório do avaliador", `FEATURES`, `LOGS`: achados 2 e 3. As ocorrências em `.aifw/specs/current/task-assessor.yaml` (linhas 113, 159-167, 177-180) são cobertas pelo delta no archive. Em `shell.py` e `test_false_blocks.py` ficam de propósito. Os demais ADRs estão anotados, substituídos ou emendados no ponto.
- `spec.md`, `technical-plan.md`, `constitution.md`, `capability-spec.yaml`, `project-charter.yaml`, `impasse.yaml`, `policy-set.yaml`, "plano técnico": achado 4. O resto é o artefato `technical-plan` (atendido por `design.md`) ou a Constituição da raiz.
- `spec validate`, `spec analyze`, `spec sync`: nenhum texto ainda os exige no fechamento da mudança. `docs/traceability.md:50` fala da CI.
- Perguntas e campos do Charter (`autonomy`, `dataClassification`, `technicalPreference`, "intake ... pergunta/campo", `audiences`): ver ressalva sobre `HOW_TO_USE.md`.
- Derivados: `docs/cli-reference.generated.md` e `PROJECT_MAP.md` atuais (gates); CHANGELOG traz "Atenção ao atualizar"; `docs/migrations.md` tem a seção da mudança.

**Eixo Standards** (questão de juízo, não reprova)

- Possível Duplicated Code / Shotgun Surgery: os sete ids de documento se repetem no schema, em `DOCUMENT_PATTERNS` (`python/aifw/intake.py`), em `docs/project-intake.md`, `HOW_TO_USE.md` e na skill.
- `documents_result` (`python/aifw/gates.py`) mistura `try/except/else` com a variável `problem`; um retorno antecipado leria melhor.
- Nenhuma violação dura de padrão documentado além dos achados acima (AGENTS.md pede conferir os outros lugares que precisam do mesmo ajuste).

**Ressalvas**

- Falta teste que grave uma lista válida não vazia por `intake set`: uma validação de caminho que recusasse tudo passaria na suíte.
- `HOW_TO_USE.md:474-483` ("Você decide") não cita os documentos, que o intake agora pergunta à pessoa.
- `docs/migrations.md:149` (e `:122`, `:139`) ainda descreve `assess report|verdict --feature`; são notas sequenciais, e a seção nova, logo abaixo, diz que os comandos saem. `CHANGELOG.md:157` cita `assessment.FEATURES`, removido agora.

Resultado: reprovado
