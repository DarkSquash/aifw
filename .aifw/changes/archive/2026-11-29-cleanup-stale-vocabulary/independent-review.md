# Revisão independente — cleanup-stale-vocabulary

## Adversário

### Escopo revisado

Diff completo da mudança (docs/authority.md, docs/migrations.md, policies/core.yaml, .aifw/effective-policy.json, CHANGELOG.md, ADR-0052, pasta da mudança), conferido contra proposal.md (AC1–AC4), os deltas `specs/claude-subagents.delta.yaml` e `specs/task-assessor.delta.yaml`, design.md e threat-model.md. Cada frase nova dos três requisitos foi conferida contra `python/aifw/assessment.py`, `python/aifw/assessment_eval.py`, `templates/claude/agents/aifw-qa.md`, `templates/claude/agents/aifw-adversary.md`, `templates/claude/skills/aifw-workflow/SKILL.md` e os testes citados.

### Verificações feitas

- REQ-SUBAGENTS-REVIEW-FLOW (delta, statement e último `then`): `review_rule` põe o adversário só em L2 CRITICAL, L3 SAFE e L3 CRITICAL. Rodei `path_context` nos nove caminhos: `aifw-adversary` aparece só nesses três; em L2 FAST, L2 SAFE e L3 FAST só `aifw-qa` aparece; L1 não cita revisor. A terceira reprovação e os eixos Spec/Standards batem com a skill (linhas 65 e 114). Nenhum dos dois revisores tem `Agent` em `tools`.
- REQ-SUBAGENTS-REVIEW-PROFILE: "L3 SAFE, a única combinação com adversário e nível abaixo de CRITICAL" é verdade pelo `review_rule`. `LIGHT_REVIEW` entra só em `complexity == "L3" and level == "SAFE"`, e o nível vem do risco final (`path_for(final_risk, ...)`). Então risco elevado pelo diff leva a CRITICAL e o aviso some. SCN-...-MESSAGE é coberto por `test_review_profile.py` (linhas 37–48). SCN-...-TEXT bate com SKILL.md:110 (L3 SAFE, só o aifw-qa, completo na dúvida e no CRITICAL) e com aifw-qa.md "Perfil leve" (tools `Read, Grep, Glob, Bash, Skill, Write`).
- REQ-ASSESSOR-SHADOW-METRICS: `report` conta `criticalDemoted` quando o veredito tem complexidade L3 e a sugestão não. `render_report` escreve "Complexidade L3 rebaixada". `run_tasks` mede `pathBelowExpected` pelo índice de complexidade. O cenário (veredito L3-CRITICAL sobre sugestão L1, com `fake` de complexidade "simples" → L1, e `pathBelowExpected == 1`) é o de `test_assessment.py:78-89` e `test_assessment_eval.py:47-71`.
- AC1: `git grep -nE "conformance eval|Exceção temporária não é override"` fora das pastas excluídas só acha a pasta ativa da mudança (proposal, design, threat-model), que vai para `.aifw/changes/archive/` no archive.
- AC2: `aifw spec sync cleanup-stale-vocabulary` (prévia) dá `pass: true` e nenhum achado. Na saída só resta "PLANNED/WORK" no REQ do avaliador que nega os valores antigos ("os valores antigos FAST, WORK, PLANNED e CRITICAL não valem"); "caminho CRITICAL" não aparece.
- AC3: `aifw resolve check` dá current true e `aifw map check` também. `pytest` nos quatro arquivos citados: 99 passed. O diff não toca `python/`, `tests_python/`, `schemas/` nem `templates/`. `aifw route eval` existe e a evidência da regra continua `routing-eval`.
- AC4: `aifw spec validate cleanup-stale-vocabulary` dá pass sem achados. `aifw spec analyze` não tem `weakTraces`. Não conferi o resultado completo de `validate --change`: a saída truncou, e o gate `independent-review` depende deste arquivo.
- Vocabulário que sobrou fora do histórico: waiver, break-glass e `aifw eval` só aparecem como negação, como nota de migração (docs/migrations.md:71, 83-91) ou em formato legado aceito (REQ-AUTONOMY-LEGACY-BREAKGLASS, schema `breakGlass` ignorado). `waived` fica no schema de trace e no specs.py, que é non-goal. Os papéis aposentados aparecem só como negação ou como lista dos removidos (`OBSOLETE_AGENTS`, docs/claude-code.md:155, docs/routing.md:29).

### Achados

Nenhum achado provado.

### Ressalvas (sem prova de falha, não reprovam)

1. `templates/claude/agents/aifw-qa.md:3` e `:9` dizem que o QA entra "depois de o aifw-adversary não achar defeito" e que "o adversário já tentou quebrá-la". Nos perfis leves há exceção, mas falta a de L2 FAST, L2 SAFE e L3 FAST, em que o REQ-SUBAGENTS-REVIEW-FLOW novo diz que só o aifw-qa revisa. A falha vem de antes e o arquivo não está no diff. Nenhum requisito do delta obriga o template a dizer isso.
2. `docs/routing.md:31` e `README.md:40` dizem, sem ressalva, que "a revisão independente tem duas etapas". É a mesma simplificação que o delta corrige no REQ-SUBAGENTS-REVIEW-FLOW. A tabela logo acima (docs/routing.md:16-26) e docs/claude-code.md:159 estão corretas, por isso é imprecisão de texto, fora do escopo declarado.
3. `templates/claude/skills/aifw-workflow/SKILL.md:62` exige `independent-review.md` "em duas etapas" para mudança com pasta, salvo nos perfis leves. Não cobre L1 CRITICAL, que tem pasta e, pelo `review_rule`, não tem revisor. A falha vem de antes, não está no diff e foge ao vocabulário tratado aqui.

## QA

Perfil de revisão: completo. O adversário rodou e não achou defeito provado.

### Critérios de aceitação

- AC1 (texto): coberto. `git grep -nE "conformance eval|Exceção temporária não é override"` fora de `docs/decisions/`, `docs/audits/`, `.aifw/changes/archive/` e `CHANGELOG.md` não acha nada (arquivos rastreados). Diff: `docs/authority.md:46` ("Não há exceção temporária (ADR-0047)..."), `policies/core.yaml:70` (`routing evaluation (aifw route eval)`), `docs/migrations.md:13` (`avaliação de roteamento (aifw route eval)`). `.aifw/effective-policy.json` traz o mesmo texto da regra e `aifw resolve check` dá `current: true`. A evidência `routing-eval` (`policies/core.yaml:76`) segue válida.
- AC2 (specs): coberto. `aifw spec sync cleanup-stale-vocabulary` (prévia) dá `pass: true`, sem achados; os três REQ saem como `modified` e os ids de cenário da prévia são os das specs aceitas (nenhum órfão). Na prévia, "PLANNED"/"WORK" só aparece na negação dos valores antigos (REQ do avaliador). Frases novas conferidas contra o código: `assessment.review_rule` (assessment.py:166) põe o adversário só em L2 CRITICAL, L3 SAFE e L3 CRITICAL, deixa L2 FAST/SAFE e L3 FAST com `aifw-qa` e L1 sem revisor; `LIGHT_REVIEW` (assessment.py:182, 324); `criticalDemoted` (assessment.py:698) e "Complexidade L3 rebaixada" (assessment.py:725); `pathBelowExpected` (assessment_eval.py:89-93). As specs aceitas ainda têm o texto antigo (claude-subagents.yaml:109-112, task-assessor.yaml:48-53) porque o `spec sync` só aplica no archive; `tasks.yaml` TASK-SPECS declara isso.
- AC3 (checks e suíte): coberto. `aifw resolve check` current true; `aifw map check` current true. O diff não toca `python/`, `tests_python/`, `schemas/` nem `templates/`. `evidence/tests.txt`: 2870 passed. No `aifw validate --change cleanup-stale-vocabulary` que rodei, o gate `build` e os demais passam; o único bloqueio era a falta da linha `Resultado:` deste arquivo, escrita abaixo.
- AC4 (spec): coberto. `aifw spec validate cleanup-stale-vocabulary` pass, sem achados; `aifw spec analyze cleanup-stale-vocabulary` pass, sem achados (3 REQ ligados a tarefa, 5 cenários verificados).

### Cenários da spec

SCN-SUBAGENTS-REVIEW-FLOW, SCN-SUBAGENTS-REVIEW-PROFILE-GATE, SCN-SUBAGENTS-REVIEW-PROFILE-MESSAGE, SCN-SUBAGENTS-REVIEW-PROFILE-TEXT e SCN-ASSESSOR-SHADOW-METRICS estão ligados a `evidence/tests.txt` em `traceability.yaml` (verifiedBy). A mudança é só de redação de requisito; o comportamento já existe e é coberto por testes existentes (`test_review_profile.py`, `test_assessment.py`, `test_assessment_eval.py`), verdes na suíte de 2870. A conferência frase a frase contra o código está na seção Adversário e repeti os pontos centrais acima.

### Documentação e artefatos

- CHANGELOG: linha nova em "Alterado" cobrindo authority, regra do core, migrations e os três REQ.
- ADR-0052: presente, `accepted`, com contexto, decisão, alternativas, consequências e rollback; ligado em `traceability.yaml` (governedBy) aos três REQ. Aprovação gravada em `approval.md`.
- `.aifw/effective-policy.json` regenerado; `.aifw/framework.lock.yaml` e `PROJECT_MAP.md` não mudam e os checks dizem atuais.
- Ressalva menor: a regra `routing.eval-before-automation` mantém `version: 2.0.0` com o texto alterado. Nenhum doc ou check do repositório exige subir a versão e o ADR-0052 declara que ela fica (mesmo mecanismo).

### Standards (principle-catalogs/ e padrões do repositório)

Diff só de texto e specs, sem código. Sem violação de padrão documentado: escopo mínimo, non-goals declarados (`waived` no schema, rotas FAST/WORK/BRAIN de `aifw route`, histórico) respeitados, nenhuma chave JSON renomeada, nenhum código ou teste alterado. Sem smell relevante.

### Ressalvas do adversário (textos fora do diff)

Avaliadas uma a uma; nenhuma impede AC1–AC4. `templates/claude/agents/aifw-qa.md:3/9`, `docs/routing.md:31`, `README.md:40` e `SKILL.md:62` carregam simplificações ("duas etapas", "o adversário já tentou") anteriores a esta mudança. Não usam o vocabulário tratado (conformance eval, exceção temporária, caminhos PLANNED/WORK/CRITICAL antigos), não estão no escopo nem nos ACs da proposta, e nenhum requisito do delta obriga esses arquivos. Ficam como ressalva para uma mudança seguinte, que tocará templates (exige `aifw claude enable` para propagar).

Resultado: aprovado com ressalvas
