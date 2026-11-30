## QA

Caminho L2 SAFE: o adversário não roda; o `aifw-qa` é o revisor único e faz os eixos Spec e Standards.

### Critérios de aceitação

- AC-1 (nenhum texto afirma duas etapas para toda L2/L3): coberto. `grep -rn "duas etapas|dois revisores|dois eixos"` em `*.md/*.yaml/*.py`, fora de `docs/decisions/`, de changes arquivadas e da pasta da mudança, só acha: `templates/claude/skills/aifw-workflow/SKILL.md:62` e a cópia em `.claude/` (já restritas a L2 CRITICAL, L3 SAFE e L3 CRITICAL), `docs/routing.md:31` e `docs/claude-code.md:163` (idem), `.aifw/specs/current/claude-subagents.yaml:81` (já restrita, texto do ADR-0052), `docs/claude-code.md:134` (outro assunto: delegação a skills do host) e entradas históricas do `CHANGELOG.md` (linhas 35, 60, 61, 71; a 7 é a nova). `README.md:40`, `docs/claude-code.md:158` e as tabelas de `docs/routing.md:22-27` batem com a tabela do ADR-0048.
- AC-2 (descrição e corpo do `aifw-qa`): coberto. `templates/claude/agents/aifw-qa.md`: a descrição diz segunda etapa em L2 CRITICAL, L3 SAFE e L3 CRITICAL e revisor único nos demais caminhos L2/L3 e nos perfis interface e texto; a abertura deixa de presumir o adversário; a nova seção "Revisor único" manda fazer o eixo Spec; "Perfil leve" remete a ela. Confere com a tabela do ADR-0048 (L2 FAST, L2 SAFE e L3 FAST só `aifw-qa`; L2/L3 CRITICAL e L3 SAFE com adversário).
- AC-3 (cópias sem drift e suíte verde): coberto. `PYTHONPATH=python python -m aifw claude check --json` devolve `{"status": "pass", "findings": []}` (rodado por mim). Diff dos textos de `templates/claude/agents/aifw-qa.md` contra `.claude/agents/aifw-qa.md` só difere nos comentários de versão e hash do rodapé. `evidence/tests.txt` mostra `2877 passed in 110.15s`. O teste `tests_python/test_review_profile.py` foi ajustado para a nova frase ("só pelo `aifw-qa`, que faz também o eixo Spec") e a frase "o `aifw-qa` faz os dois" segue presente na skill.

### Escopo acrescentado

- `templates/claude/projects-instructions.md`: "sim" vale na thread ou no chat principal, repassado pelo coordenador com a mensagem do usuário citada; toque em card do coordenador não aprova; lembrete pós-merge com `git pull`, `uv tool install --force .` e `aifw claude enable`. Bate com o ADR-0051, item 3 (`docs/decisions/ADR-0051-*.md`: "O toque num card do próprio coordenador ... não aprova nada; o coordenador deve pedir que a pessoa digite 'sim'"). A saída de `aifw claude projects` tem o mesmo conteúdo do template (só difere em fim de linha CRLF).
- `docs/claude-code.md:163`: reescrito de forma coerente com a tabela do ADR-0048 e com `docs/claude-code.md:158`. A linha 108 do mesmo arquivo já descrevia o relay do ADR-0051 e não conflita com o novo texto do template.
- `CHANGELOG.md`: duas entradas em "Alterado" cobrem o alinhamento da revisão e o texto de `aifw claude projects`. O roteamento FAST/WORK/BRAIN ficou fora, como pedido; só a descrição da tabela no `README.md:40` mudou.

### Spec (delta `specs/claude-subagents.delta.yaml`)

- A regra "revisor único faz também o eixo Spec" está no `statement` e no `then` final do cenário SCN-SUBAGENTS-REVIEW-FLOW; o texto bate com o que o template e a skill dizem. O delta ainda não está em `.aifw/specs/current/`: isso é feito pelo spec sync do archive (TASK-SPEC), como o `tasks.yaml` declara.
- Comportamento não pedido: nenhum encontrado. Código Python, hook e gate `independent-review` não foram tocados (não-objetivo respeitado).

### Standards

- Textos de agente em português, no estilo das seções vizinhas; sem duplicação ruim (o "Perfil leve" passou a remeter ao "Revisor único" em vez de repetir a definição do eixo Spec). Nada nos princípios documentados do repositório é violado pelo diff.

### Ressalvas (sem prova de falha)

1. `templates/claude/skills/aifw-workflow/SKILL.md:63` (item 7 de "Mudanças e evidências"): a frase sobre rodada de correção diz "no perfil leve, a rodada de correção volta ao `aifw-qa`, que é o único revisor". Nos caminhos L2 FAST, L2 SAFE e L3 FAST, que agora a mesma linha 62 diz serem de revisor único, o texto não diz explicitamente o mesmo; a leitura natural ("só o `aifw-qa` revisa") cobre, então fica como sugestão de redação, não defeito.
2. A linha 62 cita "nos demais caminhos L2/L3 e nos perfis leves" com certa redundância (o perfil leve é um caso de L3 SAFE); é só estilo.
3. Não verifiquei a suíte por conta própria (2877 testes, ~110 s); confiei em `evidence/tests.txt` e conferi apenas `aifw claude check`.

Resultado: aprovado com ressalvas
