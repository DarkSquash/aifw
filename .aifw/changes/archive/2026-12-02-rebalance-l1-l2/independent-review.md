# Revisão independente — rebalance-l1-l2

## Adversário

### Escopo

Eixo Spec, diff do worktree (`git diff`) contra `proposal.md` (tabela de Scope e Acceptance), `design.md`, `specs/claude-subagents.delta.yaml`, `specs/task-assessor.delta.yaml` e ADR-0055. Conferi:

- os 9 caminhos (L1..L3 × FAST/SAFE/CRITICAL) em `assessment.PATH_RULE` e `hooks.required_rank`, gerados por um teste descartável fora do projeto:
  - L1-FAST e L1-SAFE: sem planejamento, `aifw-quick`, testes e gates, rank 1;
  - L1-CRITICAL: sem planejamento, `aifw-executor`, testes e gates, rank 2;
  - L2-FAST: sem planejamento nem plano do Opus, `aifw-executor`, testes e gates, rank 2;
  - L2-SAFE: sem planejamento nem plano do Opus, `aifw-executor`, `aifw-qa` sem adversário, rank 2;
  - L2-CRITICAL, L3-SAFE: Opus planeja, `aifw-executor`, adversário e depois `aifw-qa`, rank 2;
  - L3-FAST: Opus planeja, `aifw-executor`, `aifw-qa` sem adversário, rank 2;
  - L3-CRITICAL: Opus planeja, `aifw-executor` com `model: opus`, adversário e depois `aifw-qa`, rank 3.

  Os 9 batem com a tabela da proposta (proposal.md, Scope). O piso do hook bate com `execute_rule` nos 9.
- A tabela e os bullets da skill (template e cópia `.claude/`), a descrição do `aifw-quick`, do `aifw-executor` e do `aifw-qa` (template e cópia), `docs/routing.md`, `docs/claude-code.md`, README, CHANGELOG e ADR-0055: todos descrevem a mesma tabela. `aifw claude check` deu `pass`, sem achados.
- Restos da cascata antiga: procurei "FAST de L1", "L1 e L2", "FAST fora de L3", "L2 e L3 planejados", `aifw-qa` em L2 FAST e "nível FAST" fora de `archive/`, das specs aceitas (que só mudam no archive, pelos deltas) e de ADRs antigos. Nenhum ficou em skill, templates, cópias, docs vivos ou código.
- Governança CRITICAL: `path_context` continua pedindo o plano aprovado no chat para todo nível CRITICAL, inclusive L1 CRITICAL. O adversário segue em L2 CRITICAL, L3 SAFE e L3 CRITICAL. O perfil leve continua só em L3 SAFE.
- Critério de aceitação do hook (proposal.md, Acceptance, item 2): `test_l1_fast_and_safe_accept_the_quick_executor` e `test_l2_fast_and_safe_need_the_executor` cobrem `aifw-quick` aceito em L1 FAST/SAFE e negado em L2 FAST/SAFE, e `aifw-executor` aceito nos quatro.
- Verificação:
  - `pytest tests_python`: 2972 passed;
  - `aifw validate --change rebalance-l1-l2 --json`: o único bloqueio é o `independent-review` ainda ausente.

### Achados

Nenhum achado provado.

### Ressalvas (sem prova de falha, não reabrem rodada)

1. `python/aifw/hooks.py:488` (`required_rank`) e `python/aifw/assessment.py:164` (`execute_rule`): a condição passou de `level == "FAST"` para `level != "CRITICAL"`. Por isso um caminho malformado como `"L1"` ou `"L1-"` agora recebe rank 1; antes recebia 2. Isso não ocorre na prática, porque o veredito sempre vem de `path_for`, que gera só os 9 caminhos válidos. Fica fora do modelo de ameaça (ADR-0034/0037). Uma comparação explícita, `level in {"FAST", "SAFE"}`, seria mais estrita.
2. `templates/claude/skills/aifw-workflow/SKILL.md:116`: o bullet "Para buscar no código ou fazer uma tarefa simples que não exige inteligência, use o `aifw-explorer` ou o `aifw-quick`" não diz que o hook nega o `aifw-quick` fora de L1 FAST e L1 SAFE. Essa ambiguidade já existia em L2 SAFE e L3; agora vale também para L2 FAST.
3. O requisito `.aifw/specs/current/task-assessor.yaml` REQ-ASSESSOR-COMPLEXITY-PATH (fora do delta) ainda fala em "cascata do ADR-0048". Os REQs modificados no delta passaram a citar "com os ajustes do ADR-0055". O cenário continua válido, mas o texto ficará desatualizado depois do archive.
4. `docs/decisions/ADR-0053-delegation-verdict.md:14` ainda diz "FAST fora de L3 exige 1". O ADR-0055 se declara complemento do ADR-0053, e um ADR é histórico. Mesmo assim, quem ler só o ADR-0053 verá o piso antigo.
5. No contexto de L2-FAST e L2-SAFE, o `aifw-executor` aparece duas vezes: "delegue ... ao `aifw-executor`, que planeja e executa; `aifw-executor` (Sonnet) executa". É só redundância, sem efeito.

## QA

Perfil de revisão: completo. O adversário rodou antes e não achou defeito provado. Revisei o diff do worktree contra `proposal.md`, `design.md`, `tasks.yaml`, `traceability.yaml`, os dois deltas e o ADR-0055. Fontes de padrão: `principle-catalogs/engineering-principles.yaml` e a lista de smells da skill `code-review`. Não há `CODING_STANDARDS.md` nem `CONTRIBUTING.md`.

### Critérios de aceitação

1. **O contexto do avaliador e a skill descrevem a tabela.** Atendido.
   - Código: `python/aifw/assessment.py`. `plan_rule(complexity, level)` dá "sem etapa de planejamento" em L1 e em L2 fora de CRITICAL. `execute_rule` dá `aifw-quick` só em L1 fora de CRITICAL. `review_rule` dá só testes e gates em L1 e L2 FAST, só `aifw-qa` em L2 SAFE e L3 FAST, e adversário seguido de QA no resto.
   - Testes: `tests_python/test_cascade.py` (MATRIX dos 9 caminhos, `test_the_adversary_runs_only_from_l2_critical_up`, `test_the_opus_plans_only_in_l2_critical_and_l3`, `test_the_quick_executor_runs_only_in_l1_fast_and_safe`) e `tests_python/test_role_subagents.py` (contexto de L1-SAFE, L2-FAST, L2-SAFE).
   - Skill: tabela e bullets em `templates/claude/skills/aifw-workflow/SKILL.md` batem com a tabela da proposta. O mesmo vale para `docs/routing.md`, `docs/claude-code.md`, README, CHANGELOG, ADR-0055 e as descrições dos templates `aifw-quick`, `aifw-executor` e `aifw-qa`.
2. **O hook aceita `aifw-quick` em L1 FAST e L1 SAFE e o nega em L2 FAST e L2 SAFE; `aifw-executor` passa em todos.** Atendido.
   - Código: `hooks.required_rank` dá 1 em L1 fora de CRITICAL, 3 em L3 CRITICAL e 2 no resto.
   - Testes: `tests_python/test_delegation_verdict.py`, `test_l1_fast_and_safe_accept_the_quick_executor` (4 casos por caminho) e `test_l2_fast_and_safe_need_the_executor` (parametrizado em L2-FAST e L2-SAFE, com a negação citando o caminho, `aifw-executor` e "descer nunca").
3. **Testes e gates passam; `.claude/` bate com o template.** Atendido.
   - `evidence/tests.txt`: `2972 passed in 148.40s`. Não rodei a suíte inteira de novo. Confiei na evidência gravada e no resultado dos gates abaixo.
   - `aifw claude check`, rodado por mim: `status: pass`, sem achados.
   - `aifw validate --change rebalance-l1-l2 --json`, rodado por mim sem `--write`: passaram `build`, `cli-docs`, `context-integrity`, `lint`, `manifest`, `project-map`, `secret-scan`, `session-conformance`, `tests` e `typecheck`, sem avisos. O único bloqueio é o `independent-review`, que só falta pela linha `Resultado:` deste arquivo.

### Cenários das specs

- SCN-SUBAGENTS-CASCADE, SCN-SUBAGENTS-DELEGATION e SCN-SUBAGENTS-REVIEW-FLOW: cobertos por `test_cascade.py`, `test_role_subagents.py` e pelos textos da skill e do `aifw-qa` (o revisor único agora vale só em L2 SAFE e L3 FAST).
- SCN-ASSESSOR-DELEGATION-BELOW: coberto por `test_delegation_verdict.py`. A parametrização antiga de L1-SAFE foi trocada pelas de L1 e L2, e o L3 CRITICAL com `model: opus` continua nos casos já existentes.
- SCN-ASSESSOR-DELEGATION-NO-VERDICT: não foi alterado pelo diff, e o teste existente segue na suíte.

### Eixo Standards

Sem violação dura. Os pontos abaixo são juízo, não violação.

- `assessment.py:172`: `complexity == "L1" or complexity == "L2" and level == "FAST"` mistura `or` e `and` sem parênteses. A precedência está certa e o teste da matriz a cobre, mas fica mais legível com parênteses (clean-code-naming). Possível smell menor, não bloqueia.
- Duplicação de regra entre `execute_rule` e `hooks.required_rank`: já existia, vem do ADR-0053, e o design a declara. O diff mantém as duas condições alinhadas (`complexity == "L1" and level != "CRITICAL"`) e o teste de delegação cobre as duas. Possível Duplicated Code que já estava lá, não introduzido.
- `execute_rule` e `required_rank` agora usam `level != "CRITICAL"`. Um caminho malformado como `"L1"` ou `"L1-"` recebe rank 1. É a ressalva 1 do adversário. Concordo que fica fora do modelo de ameaça, porque o veredito vem de `path_for`.
- Testes: a parametrização é direta, sem fixture nova nem abstração especulativa. O diff de teste é proporcional à mudança.

### Documentação e artefatos

- CHANGELOG, `docs/routing.md`, `docs/claude-code.md`, README e ADR-0055 (status aceita, complementa ADR-0048 e ADR-0053) estão atualizados e coerentes entre si.
- Cópias `.claude/` conferem com os templates, incluindo o hash (`aifw claude check` passou).
- Restos da cascata antiga em skill, templates e docs vivos: busquei "FAST de L1", "L1 e L2", "nível FAST" e "FAST fora de L3" e não achei. O `docs/decisions/ADR-0053-delegation-verdict.md` mantém a regra antiga, por ser registro histórico (ressalva 4 do adversário).

### Ressalvas (sem prova de falha, não reabrem rodada)

1. `traceability.yaml`: o artefato `TEST-REBALANCE-L1-L2` está `planned`, sem `path`. A evidência existe em `evidence/tests.txt` (2972 passed). Antes do archive, apontar o artefato para esse arquivo e marcá-lo `passed`. A skill pede que todo artefato `passed` aponte para um arquivo existente. Hoje nenhum gate acusa isso.
2. As ressalvas 1 a 5 do adversário seguem válidas:
   - caminho malformado em `required_rank`;
   - ADR-0053 citando o piso antigo;
   - REQ-ASSESSOR-COMPLEXITY-PATH em `.aifw/specs/current/task-assessor.yaml`, fora do delta e ainda citando só o ADR-0048;
   - bullet do `aifw-quick` na skill sem dizer que o hook o nega fora de L1 FAST e L1 SAFE;
   - `aifw-executor` repetido no contexto de L2.
3. A spec aceita (`.aifw/specs/current/*.yaml`) só muda no archive pelo spec sync. Isso está previsto em `tasks.yaml` (TASK-DOCS) e não é falha.

Resultado: aprovado com ressalvas
