# Revisão independente — attempt-limit-five

## Security

Modelo: gemini-4-neon-high; conversation_id: 66f5b323-de6e-4c77-847d-28e28c6c5c4d

**Escopo (rodada 1):** o diff `attempt-limit-five`, a proposta, o modelo de ameaça, os três deltas e `python/aifw/impasse.py`.

**Achados provados:** nenhum.

Conferido no código:

- `python/aifw/impasse.py:64` é a única mudança de comportamento no código: o teto passa a 5 em qualquer nível.
- `python/aifw/impasse.py:57-58`: a estratégia repetida sem sucesso ainda abre `OPEN` na hora.
- `python/aifw/impasse.py:67` e `:139-142`, com `python/aifw/hooks.py:346-355`: desde a primeira falha o caso tem `stopDestructiveChanges=True` e o hook nega a mutação destrutiva.
- Os commits da branch não alteram o hook nem `.aifw/permissions.yaml`.

**Ressalvas (sem prova, não reprovam):**

1. Os limites de 5 reprovações de revisão e de 5 recusas do Merger são só instrução, sem bloqueio mecânico. Já era assim com o limite de 3.
2. Em L2/L3, as mudanças não destrutivas agora se acumulam por até 4 falhas distintas em `SUSPECTED` antes do congelamento (antes, 1). O `threat-model.md` aceita esse risco.

**Não verificado:** os testes não foram rodados nesta etapa. O Gemini não leu `.aifw/permissions.yaml`, `shell.py` nem `indirect.py`, que o diff não altera.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 229dd2aa-5c13-4aee-a3b5-561796c25b4d

**Escopo (rodada 1, eixo Spec):** o diff de `attempt-limit-five`, a proposta e os critérios, o modelo de ameaça, os três deltas e `python/aifw/impasse.py`.

**Achados:** nenhum achado provado, nem do Neon nem da conferência do invólucro.

**Conferências:**

- Sonda direta de `record_attempt` em L0, L1, L2 e L3: quatro tentativas sem sucesso (alternando `failure` e `inconclusive`) deixam o caso `SUSPECTED`, a quinta o deixa `OPEN` com `distinct-attempt-limit`, e a estratégia repetida abre na segunda com `repeated-strategy`.
- Testes direcionados dos arquivos alterados e de `test_impasse_success.py`: 23 passaram (297 fora do filtro `-k`).
- Os três deltas, comparados com `specs/current/`, mantêm os cenários existentes e só trocam o limite.
- Busca por texto antigo ("terceira", "duas", "L2/L3, 2") em docs, templates, políticas, schemas e código: só restam os trechos de `specs/current/` que os deltas atualizam no archive. O "falhar duas vezes" de `docs/claude-code.md:82` é o aviso do hook, que a proposta exclui.

**Ressalvas (não reprovam):**

- A suíte completa e os gates não foram rodados nesta etapa; ficam com o `aifw-qa`.
- A CLI instalada só passa a usar o limite novo depois de `uv tool install --force .`; o `CHANGELOG.md` já avisa.

## QA

Perfil de revisão: completo.

### Critérios de aceitação (`proposal.md`)

| Critério | Evidência |
| --- | --- |
| L0 a L3: quatro falhas distintas ficam `SUSPECTED`, a quinta abre com `distinct-attempt-limit` | `python/aifw/impasse.py:64`; `tests_python/test_cuts_decisions.py` (`test_four_attempts_stay_suspected[L0..L3]` e `test_every_unsuccessful_attempt_counts_toward_the_limit` com L0, L1, L2 e L3), todos PASSED em `evidence/tests.txt` |
| Estratégia repetida abre na hora, em qualquer nível | `python/aifw/impasse.py:56-58` não lê o impacto e não mudou; `test_governance.py::test_repeated_strategy_opens_immediately` (L0, em `evidence/tests.txt`), `tests_python/test_impasse_success.py` (L3) e a sonda nos quatro níveis da seção Adversário |
| Constituição, `docs/`, skill e `projects-instructions.md` dizem cinco; nenhum texto em vigor diz duas ou terceira | `CONSTITUTION.md:87`, `docs/impasse-prevention.md:22`, `docs/claude-code.md:216`, `references/revisao.md`, `references/multica.md:20`, `references/intake-impasse.md:29`, `templates/claude/projects-instructions.md:19` (este só trata do Merger, o único limite que já citava); busca abaixo |
| Suíte e gates passam | `aifw validate --change attempt-limit-five --write`, gravado em `validation.json` nesta pasta (rodado depois desta seção, que só vale se ele passar) |

### Cenários dos deltas

- `SCN-AIFW-IMPASSE-LIMIT`: os testes de `test_cuts_decisions.py` acima.
- `SCN-SUBAGENTS-REVIEW-FLOW`: `test_role_subagents.py::test_workflow_skill_documents_the_subagents` exige "quinta reprovação".
- `SCN-WORK-RETURN-REFUSAL`: `test_project_work_rules.py::test_skill_returns_refused_pr_to_merger` exige "quinta recusa".
- `SCN-WORK-RETURN-CONFLICT` e `-USER`: texto não muda; `test_only_the_session_resolves_conflicts` e `test_skill_rules` passaram.
- Comparados por script com `specs/current/`: nenhum cenário removido nem acrescentado; só o número e, no impasse, os níveis mudam.

### Textos em vigor

Termos procurados (projeto todo, sem `changes/`): terceira/terceiro, 3ª, third, "três/3 rodadas, recusas, reprovações, tentativas", duas/dois, segunda falha/recusa/reprovação, "2 tentativas/falhas/rodadas", L0/L1, L2/L3, twice, tentativas, rodadas, quinta, cinco, `distinct-attempt-limit`, `record_attempt`, `impasse attempt`.

Achados, nenhum defeito:

- `.aifw/specs/current/` (`aifw-control-plane.yaml:152-160`, `claude-subagents.yaml:124`, `project-work-rules.yaml:9,24`): os três deltas cobrem todos no archive.
- ADR-0038:35, ADR-0076:31 e ADR-0085:22 ainda citam os números antigos, todos emendados no ponto pela nota de Status que aponta o ADR-0099.
- `CHANGELOG.md:192` ("terceira reprovação") é da versão lançada 0.5.0: histórico.
- `docs/claude-code.md:82` ("falhar duas vezes") é o aviso do hook, que não mudou (non-goal).
- `HOW_TO_USE.md:437`, `docs/cli.md:20` e `.aifw/specs/current/aifw-control-plane.yaml:398` não citam número.

Documentação da mudança: ADR-0099, notas nos três ADRs, `CHANGELOG.md:15` com "Atenção ao atualizar", `docs/` e templates atualizados. `docs/cli-reference.generated.md` não muda (gate `cli-docs`).

### Standards

- Diff dentro dos `paths` de `tasks.yaml`; ADR-0099 no formato dos demais; CHANGELOG na seção "Não lançado".
- Código: a condição por impacto sai, sem nada novo. Nenhum smell da lista a apontar.
- Não há `CONTRIBUTING.md` nem `CODING_STANDARDS.md`; o lint é do gate.

### Ressalvas (não reprovam)

1. Os limites de revisão e de Merger são instrução; os testes só conferem que o texto traz "quinta".
2. A CLI, o hook e as cópias em `.claude/` instalados só mudam depois de `uv tool install --force .` e `aifw claude enable`.

Resultado: aprovado com ressalvas
