# Revisão independente — cleanup-removed-features

## Adversário

Rodada 2 (correção). A rodada 1 está em `evidence/independent-review-1.md`. Escopo: só as correções dos dois achados e o que elas podem ter quebrado, em `proposal.md`, `design.md`, `specs/claude-subagents.delta.yaml`, `specs/task-assessor.delta.yaml`, `docs/decisions/ADR-0050-cleanup-removed-features.md` e `CHANGELOG.md`, conferidos contra `python/aifw/assessment.py` (`path_for`, linha 255; `path_context`, linha 310) e contra a saída de `aifw spec sync cleanup-removed-features --dry-run`.

### Achado 1 da rodada 1 (critério sobre as specs aceitas): corrigido

- O critério (`proposal.md`, Acceptance, linha 31), a decisão (`design.md`, Decisions, linha 28), o ADR-0050 (Decisão 5, linha 35) e o CHANGELOG agora dizem a mesma coisa: os papéis aposentados deixam de ser descritos como parte da cascata, e os nomes só aparecem como negação ou como lista dos aposentados.
- Conferido na saída do `--dry-run` (`pass: true`, `findings: []`). Procurei `planner|lead|worker|senior|SPAWN_DEPTH|aninhamento` em todo statement e cenário das specs que resultam do sync. Os únicos resultados são `REQ-SUBAGENTS-CASCADE` (statement "sem os papéis planner, lead, worker e senior" e o `then` "A skill não cita…", ambos negação), `REQ-SUBAGENTS-INSTALL` (a lista dos aposentados a remover e o cenário de migração com `aifw-planner.md`, que "sai") e `REQ-ASSESSOR-COMPLEXITY-PATH` ("nenhum caminho cita…", negação). `REQ-SUBAGENTS-NESTING` e `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` saem. As outras specs em `.aifw/specs/current/` não citam nenhum desses nomes.

### Achado 2 da rodada 1 (`SCN-SUBAGENTS-DELEGATION`, formato do caminho): corrigido

- O cenário agora diz "O contexto traz o caminho como \"L2 SAFE\" (o registro e o JSON usam L2-SAFE)", e o statement de `REQ-SUBAGENTS-DELEGATION` diz o mesmo. Isso confere com o código: `path_context` escreve `f"...(modo ativo): {complexity} {level}."` (linha 318), com espaço, e `path_for` grava `f"{...}-{...}"` (linha 257), com hífen, em `record["path"]`, que vai para o registro e para o JSON de `assess`.
- O `when` ("O avaliador entrega um caminho como L1-FAST, L2-SAFE ou L3-CRITICAL") fala do valor entregue, que tem hífen. Está correto.
- `REQ-ASSESSOR-COMPLEXITY-PATH` diz "num formato como L2-SAFE" só para o caminho, não para o contexto. O design (linha 29) e o ADR-0050 (linha 36) acrescentam que o contexto usa "L2 SAFE". Tudo coerente.

### Regressões das correções

Não encontrei nenhuma. O merge simulado pelo `--dry-run` passa sem findings: modifica `REQ-SUBAGENTS-CASCADE`, `-DELEGATION` e `-INSTALL`, remove `REQ-SUBAGENTS-NESTING` e modifica `REQ-ASSESSOR-COMPLEXITY-PATH`, como a proposta diz.

### Ressalvas (não reprovam)

- Continuam as ressalvas da rodada 1 que não eram achados: `REQ-SUBAGENTS-REVIEW-PROFILE` e `-REVIEW-FLOW` com termos da cascata antiga (o design os declara em aberto), `docs/authority.md:46` e "conformance eval(s)" em `policies/core.yaml:70` e `docs/migrations.md:13`. O critério da proposta (linha 17) continua dizendo que `docs/authority.md` linha 46 "continua verdadeira", e isso ainda é discutível diante do novo §13.
- Nesta rodada não rodei a suíte, `aifw spec validate`/`analyze` nem `aifw validate --change`. Só rodei o `--dry-run`.

## QA

Perfil de revisão: completo (L3 CRITICAL). O adversário rodou duas rodadas; a rodada 2 não deixou achado provado.

### Gates e comandos rodados agora (saída real)

| Comando | Resultado |
| --- | --- |
| `python -m pytest tests_python -q` | `2870 passed in 104.72s` |
| `aifw spec validate cleanup-removed-features` | `pass: true`, `findings: []`, capabilities `claude-subagents` e `task-assessor`, `rc=0` |
| `aifw spec analyze cleanup-removed-features` | `pass: true`, `findings: []`; requisitos 5/5 ligados a tarefa, cenários 4/4 verificados, tarefas 3/4 concluídas (a pendente é `TASK-SPECS`, ver ressalva 1); avaliação cacheada em modo shadow, probabilidades 0,995 a 0,998 por par requisito/cenário, sem `weakTraces`; `rc=0` |
| `aifw map check --json` | `current: true`, digest `140cda1a…8e1ab5`, `rc=0` |
| `aifw spec sync cleanup-removed-features --dry-run` | `pass: true`, `findings: []`; modifica `REQ-SUBAGENTS-CASCADE`, `-DELEGATION`, `-INSTALL` e `REQ-ASSESSOR-COMPLEXITY-PATH`; remove `REQ-SUBAGENTS-NESTING` |
| `python -m ruff check` e `ruff format --check` em `tests_python/test_assessor_active.py` | "All checks passed!" e "1 file already formatted" |
| `aifw validate --change cleanup-removed-features` (sem `--write`) | `blocked` só por `independent-review` (faltava a linha `Resultado:`, que este arquivo agora traz); `build`, `cli-docs` e `context-integrity` passam (os demais gates da lista não os li até o fim) |

### Critérios de aceitação (`proposal.md`)

| Critério | Evidência | Estado |
| --- | --- | --- |
| `CONSTITUTION.md` sem "Break-glass" nem "Waivers e exceções"; §9 e §13 com o texto da proposta; linha da preferência estética mantida | `git diff CONSTITUTION.md`: §9 vira "Subagentes nunca recebem capacidade que o agente pai não possui." mais "Ação que a política manda confirmar exige confirmação humana a cada vez; não há exceção temporária."; §13 vira "## 13. Exceções" com o texto exato; "Preferência estética é substituível; …" permanece. Um grep dos dois termos no repositório fora de changes, ADRs e CHANGELOG não acha a Constituição | Cumprido |
| README princípio 6 com o texto novo | `git diff README.md` linha 179, texto idêntico ao da proposta | Cumprido |
| `.aifw/charter.yaml` sem "conformance evals" | `git diff`: linha 19 agora "avaliação de roteamento" | Cumprido (Charter reaberto, ver ressalva 5) |
| Depois do archive, specs aceitas sem os papéis aposentados como cascata | Aplicação só no `aifw spec sync` do archive, que ainda não rodou. O `--dry-run` passa e a conferência do adversário (rodada 2) mostra que os nomes restam só como negação ou lista dos aposentados | Provado por simulação; efetivo só no archive |
| Teste `test_assessor_active.py` com asserção corrigida | `git diff`: `f.startswith("hook ")` com comentário do motivo; a suíte inteira passa | Cumprido |
| `REQ-SUBAGENTS-CASCADE`, `-DELEGATION` e `-INSTALL` descrevem cinco papéis e a cascata L1/L2/L3 por FAST/SAFE/CRITICAL, conferidos contra o código | Delta `specs/claude-subagents.delta.yaml`; conferência do adversário (rodadas 1 e 2) contra `assessment.py`, `claude.py` e `templates/claude/agents/`; `tests_python/test_cascade.py` passa na suíte | Cumprido |
| `REQ-SUBAGENTS-NESTING` não existe mais | `operations.removed` no delta; `--dry-run` lista a remoção | Cumprido na simulação; efetivo no archive |
| `REQ-ASSESSOR-COMPLEXITY-PATH` cita `L2-SAFE` e `model: opus` em L3 CRITICAL | `specs/task-assessor.delta.yaml` | Cumprido na simulação; efetivo no archive |
| ADR-0050 liga ADR-0047 e ADR-0048, traz RFC (motivação, alternativas, riscos) e diz que a Constituição passa a refletir a remoção | `docs/decisions/ADR-0050-cleanup-removed-features.md`: cabeçalho `Relates: ADR-0047, ADR-0048`, seção RFC com Motivação, Decisão, Alternativas e Riscos, e a frase "A Constituição passa a refletir a remoção do break-glass e do waiver decidida no ADR-0047" na Decisão 2. Status `accepted` coerente com a aprovação em `approval.md` | Cumprido |
| `spec validate`, `spec analyze`, `spec sync --dry-run`, `validate --change --write` sem bloqueios; suíte passa; revisão aprovada | Os três primeiros e a suíte rodados acima, sem bloqueio. `validate --change` bloqueia só pela linha `Resultado:` desta revisão. Não rodei `--write` (grava arquivos) | Cumprido, salvo o `--write`, que cabe ao agente principal depois desta linha |

### Tarefas e rastreabilidade

- `TASK-NORMS`, `TASK-ADR` e `TASK-CHANGELOG` estão `done`; `TASK-SPECS` está `pending` por desenho ("aplicados às specs aceitas só por `aifw spec sync` no archive"). O `spec analyze` mostra 3/4.
- `traceability.yaml`: os quatro requisitos modificados têm `governedBy ADR-0050`, os quatro cenários têm `verifiedBy TEST-CLEANUP-REMOVED-FEATURES` e o design está ligado. O grafo do `analyze` fecha sem findings.
- Aprovação: `approval.md` registra "sim" de `human:DarkSquash` em 2026-11-29T19:27:57Z, e `change.yaml` o espelha.

### Documentação e artefatos derivados

- CHANGELOG: entrada em "Alterado" (linha 7) coerente com o critério corrigido (nomes só como negação ou lista dos aposentados).
- ADR-0050: presente, `accepted`, com rollback e consequências.
- `PROJECT_MAP.md`: `aifw map check` dá `current: true`; a pessoa ainda precisa de `aifw intake approve` (o `aifw intake status` mostra `charterApproved: false`, `nextAction: aifw intake approve --by human:<identity>`).
- `threat-model.md`: cobre as seis categorias STRIDE com controle, evidência e risco residual; T-005 (Charter reaberto bloqueia fluxos) e T-006 (leitura do corte como licença) conferem com o texto restritivo do §9/§13. Sem superfície de execução nova.
- `migration.md`: coerente (sem migração de dados; passo único `aifw intake approve`; rollback por revert).
- Referências residuais a "break-glass" fora do escopo e legítimas: `docs/migrations.md` linhas 83 a 91 (nota de migração do ADR-0047), `schemas/permissions.schema.json:97` ("Ignorado… removido"), `.aifw/specs/current/agent-autonomy.yaml:57` (compatibilidade de leitura da chave antiga) e `tests_python/test_audit_features.py:88` (teste dessa compatibilidade). Nenhuma contradiz o novo texto.

### Eixo Standards (skill `code-review`, aplicado ao diff por mim)

- Fontes: `AGENTS.md` do projeto (comunicação, efeitos relacionados, escopo), `principle-catalogs/engineering-principles.yaml` e a lista de smells do `code-review`. Não há `CODING_STANDARDS.md` nem `CONTRIBUTING.md`.
- O único código do diff é uma linha de teste: `f.startswith("hook ")` com comentário de uma linha que explica o porquê. Nome, escopo e formatação corretos (`ruff` limpo). Nenhum smell aplicável (sem duplicação, sem abstração nova, sem generalidade especulativa).
- Texto normativo: edições mínimas, sem cláusula nova além da decidida; o `AGENTS.md` pede conferir efeitos relacionados, e a varredura de "Break-glass", "Waivers e exceções" e âncora do §13 foi feita (sem testes ou docs que dependam do título). Sem violação.

### Ressalvas (não reprovam)

1. `TASK-SPECS` continua `pending` e o `spec analyze` mostra 3/4 tarefas. É coerente com o desenho (o sync ocorre no archive), mas o agente principal deve marcá-la `done` quando rodar o `aifw spec sync`/archive; o efeito real nas specs aceitas só é verificável depois disso.
2. A evidência gravada `evidence/tests.txt` cobre só 4 arquivos de teste (99 passed) e não registra o `--dry-run`, o `spec validate`/`analyze` nem a suíte completa. A suíte completa (2870 passed) e os gates acima foram rodados por mim e constam apenas neste arquivo; se a pessoa quiser a prova no `evidence/`, o agente principal deve regravar `tests.txt` com a suíte inteira. A ligação `verifiedBy` dos quatro cenários para esse único arquivo de teste é indireta (o delta é texto; quem o verifica de fato é o `--dry-run` e a conferência contra o código).
3. A edição em `tests_python/test_assessor_active.py` está na proposta (Acceptance), mas não consta em nenhum `paths` de `tasks.yaml`. Rastro incompleto, sem efeito no resultado.
4. Textos que a proposta deixou fora e que destoam do novo §13 ou da cascata do ADR-0048: `docs/authority.md:46` ("Exceção temporária não é override permanente: registre-a em ADR ou mude a regra."), "conformance eval" em `policies/core.yaml:70` (e no compilado `.aifw/effective-policy.json`) e `docs/migrations.md:13`, e `REQ-SUBAGENTS-REVIEW-PROFILE`, `-REVIEW-FLOW` e o cenário de `REQ-ASSESSOR-SHADOW-METRICS` ("sugestão WORK"). O design declara os dois primeiros como questão em aberto para a pessoa; a proposta afirma que `docs/authority.md:46` "continua verdadeira", o que é discutível mas não falso a ponto de bloquear. Convém abrir uma mudança de seguimento.
5. Charter reaberto: `charterApproved: false` até a pessoa rodar `aifw intake approve --by human:<identidade>`; o `PROJECT_MAP.md` também depende dessa aprovação conforme o brief. Ação humana, fora do meu alcance.
6. O `aifw validate --change` (sem `--write`) criou artefatos de build locais (`python/aifw_cli.egg-info`) fora do controle de versão; `git status` não os mostra, então não afetam o diff.

Resultado: aprovado com ressalvas
