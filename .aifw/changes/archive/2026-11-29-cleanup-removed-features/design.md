# Design — Limpar referências a recursos removidos

## Context

Mudança só documental e normativa. O código já reflete o ADR-0047 (sem `waiver`, `break-glass`, `eval`, `gates check`) e o ADR-0048 (`AGENTS` com cinco papéis, `OBSOLETE_AGENTS`, `path_context` com o caminho "L2 SAFE", sem aviso de aninhamento). Os textos abaixo ainda descrevem o estado anterior:

- `CONSTITUTION.md` §9 e §13 (pendência declarada no ADR-0047 item 5);
- `README.md` princípio 6;
- `.aifw/charter.yaml` linha 19;
- `claude-subagents.yaml`: `REQ-SUBAGENTS-CASCADE`, `-DELEGATION` e `-INSTALL` citam planner, lead, worker, senior e nove subagentes; `REQ-SUBAGENTS-NESTING` cobre um aviso que não existe mais;
- `task-assessor.yaml`: `REQ-ASSESSOR-COMPLEXITY-PATH` cita os caminhos FAST/WORK/PLANNED/CRITICAL e `aifw-senior`.

Verificado no código: `claude.AGENTS` tem `aifw-explorer`, `aifw-quick`, `aifw-executor`, `aifw-adversary` e `aifw-qa`; `templates/claude/agents/*.md` traz modelo e esforço (haiku/low, haiku/low, sonnet/medium, opus/high, sonnet/high) e o explorer só com `Read, Grep, Glob`; o adversário não tem `Edit`, o QA tem `Skill`; `assessment.COMPLEXITY_LEVEL`, `RISK_LEVEL` e `execute_rule` produzem a tabela do ADR-0048; `tests_python/test_cascade.py` cobre a cascata, os cinco papéis, a remoção dos aposentados e a skill.

## Approach

1. Escrever o ADR-0050 (L3) e ligá-lo no `traceability.yaml`.
2. Escrever os deltas em `specs/`, um por capability: `claude-subagents.delta.yaml` (3 modified, 1 removed) e `task-assessor.delta.yaml` (1 modified). IDs de requisito e de cenário preservados; só o texto muda.
3. Depois da aprovação da mudança, aplicar as edições de texto em `CONSTITUTION.md`, `README.md` e `.aifw/charter.yaml`, e a nota no `CHANGELOG.md`.
4. `aifw spec sync` aplica os deltas às specs aceitas no archive; elas não são editadas à mão.
5. Rodar a suíte, `aifw validate --change`, e a revisão independente (adversário, depois QA).
6. A pessoa roda `aifw intake approve` para reaprovar o Charter reaberto.

## Decisions

- O texto da Constituição é o aprovado no chat; não se acrescenta cláusula além do que o ADR-0047 já decidiu (sem exceção temporária).
- `REQ-SUBAGENTS-NESTING` é removido, não modificado: o aviso e o plano B de implementar a parte saíram com o planner e o lead.
- As specs aceitas deixam de descrever os papéis aposentados como parte da cascata; os nomes só aparecem como negação ("não cita…") ou como lista dos aposentados.
- O caminho no registro e no JSON tem o formato `L2-SAFE` (o contexto do hook escreve "L2 SAFE"); FAST/WORK/PLANNED/CRITICAL deixam de ser valores válidos (ADR-0048 item 7).

## Risks and rollback

- Reabrir o Charter bloqueia o que dele depende até a pessoa rodar `aifw intake approve`. Risco aceito e avisado.
- Um texto de requisito que afirme mais do que o código faz seria falso: mitigado conferindo cada frase contra `assessment.py`, `claude.py`, os templates e `test_cascade.py`.
- Remover o requisito do aninhamento tira a cobertura de um comportamento que já não existe; sem perda.
- Rollback: reverter o commit da mudança. Nenhum formato persistido muda: as specs aceitas, a Constituição, o README e o Charter voltam ao texto anterior, e o Charter precisa ser reaprovado.

## Questões em aberto (decisão da pessoa, fora deste delta)

- `REQ-SUBAGENTS-REVIEW-PROFILE` e o cenário `SCN-SUBAGENTS-REVIEW-PROFILE-MESSAGE` ainda falam em "PLANNED ou CRITICAL" e "L2 ou L3 de risco baixo ou médio"; o ADR-0048 item 6 limita o perfil a L3 SAFE. Incluir como `modified` neste delta?
- `REQ-SUBAGENTS-REVIEW-FLOW` diz que a revisão de "L2 e L3" tem duas etapas; pela tabela, o adversário só roda em L2 CRITICAL, L3 SAFE e L3 CRITICAL. Incluir?
- `REQ-SUBAGENTS-MANDATORY-ORCHESTRATION` continua verdadeiro (cita aifw-executor e aifw-quick).
