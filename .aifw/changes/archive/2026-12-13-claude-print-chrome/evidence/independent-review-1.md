# Revisão independente — claude-print-chrome

## Adversário

Escopo: diff não commitado (`python/aifw/shell.py`, `tests_python/test_agent_autonomy.py`, `docs/claude-code.md`, `CHANGELOG.md`), ADR-0063, `proposal.md` (Acceptance), `design.md`, `specs/agent-autonomy.delta.yaml`. Objetivo da regra (pedido do revisor-chefe): liberar `claude -p --chrome` sem deixar o agente forjar aprovação nem abrir uma sessão filha sem o hook. Modelo de ameaça aceito: erro do agente, não agente hostil; `-pc` é resíduo aceito.

Conferido sem achado:
- Os critérios de aceitação literais: os 13 flags listados são negados, também como `--flag=valor` (`claude -p --chrome --resume=abc x` → `approval: True`). `claude -p sim` segue negado. `claude -p --chrome x` e `claude --print --chrome x` não são negados.
- `tests_python/test_agent_autonomy.py`: 159 passed. `evidence/checks.txt` registra a suíte completa (1284 passed).
- Uma sessão nova com um único prompt não aprova: `requested_here` compara o `session_id` com `.aifw/runs/approvals/<id>.session` (`hooks.py:1041`). Enquanto há pedido pendente, a sessão que pediu fica congelada (`pre_tool_use`) e nem consegue lançar a filha.
- O CHANGELOG e `docs/claude-code.md` foram atualizados. `.aifw/specs/current/agent-autonomy.yaml:43` ainda diz que todo `claude -p` é negado, mas o delta só é aplicado no arquivamento; é o fluxo normal.

### Achado 1 (média): `--safe-mode` e `--restricted` abrem a filha sem o hook e passam pela regra

- Onde: `python/aifw/shell.py`, `CLAUDE_PRINT_BLOCKERS` (linhas 790-794) e a condição em `forges_prompt` (linhas 806-807).
- Contra o quê: `design.md`, Context ("O outro risco é a sessão filha rodar sem o hook (`--bare`, `--settings`, `--setting-sources`)"). `ADR-0063`, Consequências ("Ela roda sob o mesmo hook do projeto"). `specs/agent-autonomy.delta.yaml`, then[2] ("salvo com uma flag que [...] desliga a governança [...]"). O objetivo da regra declarado pelo revisor-chefe é não deixar a filha rodar sem o hook.
- Cenário: o agente roda `claude -p --chrome --safe-mode "gera imagem"`, por exemplo depois de uma falha de plugin ou MCP, já que o help oferece `--safe-mode` "for troubleshooting a broken configuration". Ou roda `claude -p --chrome --restricted ...`. O hook não nega nada disso. A filha sobe sem o `aifw-hook`: o hook do AIFW está só no `.claude/settings.json` do projeto, e `~/.claude/settings.json` não tem chave `hooks` (conferido).
- Efeito concreto: sem o hook, valem só as permissões padrão do `-p`, e elas deixam o `Read` ler arquivos da pasta de trabalho. Com isso a filha pode ler `.env`, que o hook nega como `secret-read` (`hooks.py:627-629`, ADR-0037), e tem o navegador da pessoa, já logado, para mandar o conteúdo para fora. É a mesma classe de risco de `--bare`, que a spec bloqueia.
- Evidência:
  - `python -c "...analyze(c)..."` (em `python/`), saída `kind`/`approval`:
    - `'claude -p --chrome --bare x' filesystem-write True`
    - `'claude -p --chrome --safe-mode x' filesystem-write False`
    - `'claude -p --chrome --restricted x' filesystem-write False`
    - `'CLAUDE_CODE_SIMPLE=1 claude -p --chrome x' filesystem-write False`
  - `claude --help` do CLI instalado (2.1.346):
    - `--safe-mode`: "Start with all customizations (CLAUDE.md, skills, installed plugins, hooks, MCP servers, ...) disabled ... Sets CLAUDE_CODE_SAFE_MODE=1".
    - `--restricted`: "ignores user, project and local settings files (managed settings and --settings still apply)".
    - `--bare`: "Sets CLAUDE_CODE_SIMPLE=1".
  - As variáveis `CLAUDE_CODE_SIMPLE=1` e `CLAUDE_CODE_SAFE_MODE=1` antes do `claude` têm o mesmo efeito e também não são vistas, porque `program_at` pula as atribuições.
- Limite da prova: não lancei a filha para observar o hook sem rodar, porque usaria a própria brecha. O comportamento do CLI vem do help oficial da versão instalada.
- Correção sugerida: incluir `--safe-mode` e `--restricted` em `CLAUDE_PRINT_BLOCKERS` e negar quando houver uma atribuição `CLAUDE_CODE_SIMPLE`/`CLAUDE_CODE_SAFE_MODE`. Também cabe registrar no ADR que a lista é uma lista de bloqueio presa à versão do CLI e que flags novas passam por padrão. Alternativa mais estável: aceitar só flags conhecidas como seguras junto com `--chrome`.

### Ressalvas (não reprovam)

1. O argumento central do design ("Uma sessão nova [...] não aprova nem cancela nada") não vale para uma filha com várias mensagens. `claude -p --chrome --input-format stream-json` aceita vários turnos na mesma sessão. No primeiro, a filha roda `aifw spec request-approval <id>`, e o hook grava a filha como dona (`hooks.py:811-814`). No segundo, um "sim" chega como `UserPromptSubmit` da mesma sessão e aprova. Não executei. Fica fora do escopo porque exige forja deliberada (ADR-0034/0037), mas o texto do ADR afirma algo que não vale em geral.
2. Com `cd <pasta fora do projeto> && claude -p --chrome ...`, a filha sobe sem o `.claude/settings.json` do projeto, logo sem o hook. O hook não nega (`'cd C:/tmp && claude -p --chrome x' ... False`). O efeito é menor que no achado 1, porque fora da pasta de trabalho as leituras e escritas pedem permissão, e no `-p` isso vira recusa. Ainda assim, é uma filha sem governança.
3. `-rabc` (valor colado à flag curta) não é detectado (`'claude -p --chrome -rabc x' ... False`). É da mesma família do resíduo aceito `-pc`.
4. `--permission-prompts host` com `--permission-prompt-tool` desfaz a premissa do ADR de que "em `-p` um 'ask' vira recusa": o ask passa a ir para uma ferramenta MCP. Isso exige um servidor MCP que aprove sozinho, então é um caminho hostil.
5. `--cloud` não é bloqueado. Em outro ponto, o projeto pede confirmação para delegar a uma sessão na nuvem ("outside this machine's AIFW hooks", `hooks.py:655-657`). Na prática, a nuvem sem `aifw-hook` cai no `exit 2` do `settings.json`. Não verifiquei.
6. `--allowedTools` amplia permissões, mas o hook continua rodando na filha. Não verifiquei se uma regra de allow passa por cima do "ask" do hook no `-p`.

Resultado: reprovado
