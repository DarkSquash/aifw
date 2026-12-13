# ADR-0059: Resolver conflitos de PR com claude-code-action

- Status: superseded por [ADR-0063](ADR-0063-remove-resolve-conflicts.md)
- Date: 2026-12-11
- Impact: L2
- Change: `claude-mention-action`

## Contexto

O card PRA-11 pediu integrar a `anthropics/claude-code-action` ao repositório. O uso pretendido é resolver conflitos de merge nos PRs. No modo de menção, a action é instruída a não fazer merge nem rebase (docs/faq.md da action), então um `@claude` não resolve conflitos sozinho. O repositório é público e cada execução gasta créditos da API.

## Decisão

1. Criar `.github/workflows/resolve-conflicts.yml`, disparado em `pull_request` (opened, synchronize, reopened) e em `push` na `main`. A action não aceita o evento `push`, então o push na `main` só redespacha o workflow como `workflow_dispatch`, que também permite rodá-lo à mão.
2. Merge, commit e push ficam com passos de shell. A action roda em modo automação (com `prompt`), só edita arquivos e tem apenas `Read,Edit,Grep,Glob`.
3. O job `find` monta a matriz de PRs: o próprio PR no evento de PR, ou todos os PRs abertos contra a `main` no `workflow_dispatch` (vindo do push). PRs de fork ficam de fora.
4. O job `resolve` roda por PR, com `concurrency` por número de PR. Ele faz `git merge --no-commit --no-ff origin/<base>`. Sem conflito, aborta o merge e termina sem chamar a API.
5. Com conflito, a action resolve os arquivos listados. Um passo de shell confere que não restam marcadores (`<<<<<<<`, `=======`, `>>>>>>>`) nem arquivos não resolvidos; se restarem, falha sem enviar nada. Depois faz o commit do merge e o push.
6. O push usa `steps.claude.outputs.github_token` (token do app do Claude), porque pushes com o `GITHUB_TOKEN` não disparam outros workflows e o CI não rodaria de novo.
7. Autenticar com chave de API do Console no secret `ANTHROPIC_API_KEY`. Não fixar modelo.

## Alternativas descartadas

- `@claude` genérico em issues e PRs: o usuário não quer.
- Disparo manual por comentário: o usuário quer automático.
- Push com `GITHUB_TOKEN`: não redispara o CI.
- Dar `Bash`/git à action: ela faria merge, commit e push por conta própria, com mais superfície e menos controle.
- OAuth token do plano (`claude_code_oauth_token`): o usuário escolheu a chave de API.

## Consequências

- O custo de API só ocorre quando há conflito real. Sugere-se definir um limite de gasto no Console.
- A resolução semântica pode errar. O CI roda de novo sobre o push e o merge do PR continua humano.
- Sem o app do Claude instalado, o token não serve para redisparar o CI.
- O usuário cria a chave de API, cadastra o secret `ANTHROPIC_API_KEY` e instala o app em github.com/apps/claude.
- PRs de fork não são tratados.
- Rollback: apagar o workflow e revogar a chave.
