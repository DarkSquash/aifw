# Skills obrigatórias por tipo de tarefa — plano

**Goal:** um hook de usuário exige as skills certas antes do passo que cada uma cobre, em qualquer projeto.
**Architecture:** módulo novo e isolado `python/aifw/skill_gate.py`, comando `aifw-skills`, tabela YAML do usuário, registro pelo `aifw claude install`.
**Tech stack:** Python, PyYAML (já é dependência), pytest.
**Spec:** `specs/skill-gate.yaml`, `proposal.md`, `design.md`.

## Global constraints

- Não alterar `hooks.py`, `hook_session.py`, `hook_control.py`, `hook_roles.py`, `shell.py`, `indirect.py`: outras mudanças estão nesses arquivos.
- Falha aberta sempre: exceção, YAML inválido, payload estranho, transcrição ilegível → sai 0 sem negar (aviso em stderr ou no contexto).
- Mensagens ao agente em português; comentários no código em inglês, como no resto do pacote.
- Nenhuma dependência nova. Importar `yaml` só quando preciso; nada de `aifw.shell`.
- Nunca escrever no `~/.claude` real nos testes: tudo recebe `home`.

## Tabela (`templates/skill-packs.yaml` → `~/.claude/skill-packs.yaml`)

Chaves: `version: 1`; `enabled: true`; `read_only_agents: [...]`; `packs: [{task, mode, files, commands, skills, mcps, note}]`. `mode`: `required` | `suggested` | `remind`.

`required`:
- Tela web — files `*.html *.css *.scss *.tsx *.jsx *.vue *.svelte *.astro` — `ui-ux-pro-max, impeccable, modern-web-guidance, web-design-guidelines`; note: "web-design-guidelines revisa no fim; busque as regras dela com `firecrawl scrape`, porque WebFetch pode estar bloqueado".
- Tela Flutter — files `*/screens/*.dart */pages/*.dart */widgets/*.dart */views/*.dart */ui/*.dart *_page.dart *_screen.dart *_widget.dart *_view.dart` — `ui-ux-pro-max, impeccable`.
- SQL ou migração — `*.sql */migrations/*` — `supabase-postgres-best-practices`.
- Contrato OpenAPI — `*openapi*.yaml *openapi*.yml *openapi*.json` — `openapi-spec-generation`.
- Decisão técnica (ADR) — `*/ADR-*.md */adr/*.md` — `architecture-decision-records`.
- Instrução para agentes — `SKILL.md CLAUDE.md AGENTS.md` — `writing-for-agents`.
- Abrir PR — commands `gh pr create` — `pr`; note: "mantenha as linhas que o projeto exige no corpo (atribuição, `AIFW:`)".
- Plano para aprovar no aifw — commands `aifw spec request-approval` — `writing-plans`; note: "grave o plano na pasta da mudança e ignore a passagem final para executing-plans e subagent-driven-development".

`suggested` (declaradas na linha `Skills:` ao delegar): bug → `diagnosing-bugs, test-driven-development`; função nova → `test-driven-development`; API ou configuração sensível → `sharp-edges:sharp-edges, insecure-defaults:audit`; dependência nova → `supply-chain-risk-auditor:supply-chain-risk-auditor`; validação, conversão, parser → `property-based-testing:property-based-testing`; corrigir revisão ou recusa de PR → `receiving-code-review`; pedido novo e vago → `brainstorming`; dúvida de tela ou lógica antes de construir → `prototype`; tarefas independentes → `dispatching-parallel-agents`; módulos → `codebase-design, domain-modeling`; código grande → `graphify`; auditoria de segurança do projeto inteiro, só a pedido → `security-audit, static-analysis:semgrep, supply-chain-risk-auditor:supply-chain-risk-auditor`; React → `vercel-react-best-practices`; shadcn → `shadcn`; animação → `design-motion-principles`; texto de venda → `copywriting`; gráfico ou painel → `dataviz`; página baseada em outro site → `firecrawl-website-design-clone`; Figma → `figma:figma-design-to-code`, mcps `figma`; testar tela → `playwright-cli`; recurso com IA → `claude-api`, mcps `claude-platform docs`; ler PDF, Word, Excel, PowerPoint → mcps `markitdown`; criar ou editar documento → `anthropic-skills:docx, anthropic-skills:pdf, anthropic-skills:pptx, anthropic-skills:xlsx`; Google Drive/Docs/Sheets/Slides → `anthropic-skills:google-workspace`; imagem nova → mcps `nano-banana` (note: cobra por imagem); biblioteca → `find-docs`; pesquisa na web → `firecrawl-search`; página conhecida → `firecrawl-scrape`; configurar o Claude Code → `update-config`; painel ou tema do Claude Code → `plugin-authoring`; criar uma skill → `writing-skills`; passo que só a pessoa pode fazer → `wizard`.

`remind` (só a pessoa digita; o agente lembra o comando): `setup-matt-pocock-skills` uma vez por projeto, antes da primeira `code-review`; `improve-codebase-architecture` código difícil de mudar; `to-questionnaire` decisão que depende de outra pessoa; `writing-fragments` começar artigo; `writing-shape` montar o artigo.

`read_only_agents`: `Explore, Plan, claude-code-guide, statusline-setup, fork, aifw-explorer, aifw-security, aifw-adversary, aifw-tester, aifw-qa, differential-review:adversarial-modeler, sharp-edges:sharp-edges-analyzer`.

## Task 1: `skill_gate.py` e o comando

Interfaces: `handle(payload, home=None) -> dict | None`; `main() -> int` (lê stdin em UTF-8 e imprime JSON, como `hooks.main`); `pyproject.toml`: `aifw-skills = "aifw.skill_gate:main"`.

Estado: `~/.claude/skill-gate/<session_id>.jsonl` (nome saneado), linhas `{agent, skill}` | `{agent, denied: chave}` | `{agent, released: chave}`; arquivos com mais de 30 dias saem no `SessionStart`.

- `SessionStart`: `additionalContext` com a tabela compacta (um item por linha), a regra da linha `Skills:` e que subagentes não acessam MCP quando a lista de ferramentas deles não os tem, então a sessão usa o MCP antes e passa o resultado.
- `PreToolUse` `Skill`: registra `tool_input.skill` (último segmento depois de `:`) para `agent_id` (ou `""`).
- `PreToolUse` `Edit|Write`: junta as skills dos pacotes `required` cujos `files` casam (`fnmatch` sobre o caminho com `/`, sem diferenciar maiúsculas, no nome ou no caminho inteiro) com as citadas no pedido do subagente; tira as carregadas e as não instaladas; se sobrar, nega. Arquivo na pasta temporária do sistema não conta.
- Pedido do subagente: `Path(transcript_path).with_suffix("") / "subagents" / f"agent-{agent_id}.jsonl"` (e, se o próprio `transcript_path` já for o do subagente, ele), primeira mensagem `user`. Linha `^\W*Skills:\s*(.+)$`; `nenhuma` não exige nada, nem os pacotes por arquivo.
- `PreToolUse` `Bash|PowerShell`: pacotes `required` por `commands`, casando as palavras do comando no texto.
- `PreToolUse` `Agent|Task` com tipo fora de `read_only_agents`: sem linha `Skills:` com conteúdo, nega e mostra o formato; `nenhuma` sem motivo também nega.
- Instalada = `SKILL.md` em `<home>/.claude/skills/<nome>` ou `<cwd>/.claude/skills/<nome>`, ou, com prefixo, em `<home>/.claude/plugins/{cache,synced}/**/skills/<nome>`. Skill de pacote exigido que falta aparece uma vez no contexto do `SessionStart`.
- Terceira tentativa com a mesma chave do mesmo agente: libera e registra `released`.

Testes em `tests_python/test_skill_gate.py`, escritos antes: um por cenário da spec, mais: carregada pela sessão não vale para o subagente; prefixo de plugin; `Skills: nenhuma (ajuste de uma linha)`; caminho do Windows; YAML inválido; `enabled: false`; payload sem `session_id`; tipo de ferramenta desconhecido.

## Task 2: `aifw claude install`

`install_command(home)` também cria a tabela se não existir e registra os hooks: `SessionStart`; `PreToolUse` matcher `Skill|Edit|Write|Agent|Task`; e, por comando da tabela, um handler `Bash` e um `PowerShell` com `if` (`"Bash(gh pr create *)"`). Comando: `aifw-skills || true`. Reusar `hook_events` para validar a forma; gravação atômica; `settings.json` inválido: não toca, devolve o aviso e o `/aifw` é instalado mesmo assim. `enabled: false` remove o registro. `check` acusa hook ausente quando a tabela existe e está ligada. Testes: idempotência, hooks alheios preservados, tabela editada preservada, `enabled: false`, JSON inválido.

## Task 3: aifw e documentação

- `REQUIRED_SKILLS` sem `grill-me`; textos de `HOW_TO_USE.md`, `docs/claude-code.md`, `docs/project-intake.md` sem `grill-me`, `design-mobile-apps`, `setup-pre-commit`, `git-guardrails-claude-code`, `research`, `triage`, `to-spec`, `to-tickets`; a linha do superpowers instala só `brainstorming, writing-plans, writing-skills, receiving-code-review, test-driven-development, dispatching-parallel-agents`; `diagnosing-bugs` entra na linha do mattpocock. ADRs aceitos não mudam, exceto uma nota no ADR-0013 se o item 2 ficar falso.
- `templates/claude/skills/aifw-workflow/references/mudancas.md`: em "Plano e delegação", o plano de L2 CRITICAL e L3 segue a skill `writing-plans` e fica em `.aifw/changes/active/<id>/plan.md`; ao delegar, a linha `Skills:`.
- `aifw-executor.md` e `aifw-quick.md`: uma linha: carregue pela ferramenta Skill, antes de editar, as skills da linha `Skills:` do pedido.
- Seção curta "Skills obrigatórias" no `HOW_TO_USE.md` e em `docs/claude-code.md`: editar a tabela, desligar, limites (carregada não é seguida; escrita pelo terminal não é vista; formato da transcrição é interno; terceira tentativa libera).
- `docs/decisions/ADR-0100-skill-gate.md`; `CHANGELOG.md`; referência de CLI e mapa regenerados se mudarem.
- `scripts/skill_usage.py`: conta skills por sessão e por subagente nas transcrições, e quantos subagentes de execução carregaram ao menos uma; só leitura, sem imprimir conteúdo de conversa.

## Review focus

1. `settings.json` do usuário com outros hooks, comentários ou forma inesperada: nunca perder conteúdo.
2. Subagente sem a ferramenta Skill: libera na terceira tentativa, não trava.
3. Subagentes em paralelo escrevendo no mesmo arquivo de estado.
4. Sessão retomada ou compactada: não exigir de novo à toa.
5. Texto longo com `Skills:` no meio do pedido (citado num exemplo): vale a primeira linha.
