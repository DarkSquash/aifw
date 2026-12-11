# Proposal — Resolver conflitos de PR com claude-code-action

## Intent

Workflow do GitHub Actions que, em todo PR aberto/atualizado e a cada push na `main`, tenta o merge da base em cada PR do próprio repositório e, só havendo conflito, usa `anthropics/claude-code-action@v1` (secret `ANTHROPIC_API_KEY`) para resolver os marcadores; o commit e o push são feitos por passos de shell com o token do app do Claude, para o CI rodar de novo. Card PRA-11. Substitui o workflow genérico de @claude (o usuário quer só conflitos).

## Scope

- `.github/workflows/resolve-conflicts.yml`; remover `.github/workflows/claude.yml`.
- ADR-0059 e CHANGELOG reescritos para o novo escopo.

## Non-goals

- @claude genérico, PRs de fork, rebase, OAuth do plano Claude.
- Criar a chave, o secret ou instalar o app: tarefa do usuário.

## Acceptance

1. Dispara em `pull_request` (opened, synchronize, reopened) e em `push` na `main`; no push, cobre todos os PRs abertos contra a `main` que não são de fork.
2. Sem conflito no merge de teste, o job termina sem chamar a action (sem custo de API).
3. Com conflito, a action recebe só ferramentas de leitura e edição de arquivos (sem Bash/git).
4. Se sobrar marcador de conflito, o job falha e não faz push; senão commit do merge e push na branch do PR.
5. O push usa o token de saída da action (app do Claude) para disparar o CI; chave só via `secrets.ANTHROPIC_API_KEY`.
6. PRs de fork são ignorados; concorrência por PR evita execuções paralelas na mesma branch.
7. YAML válido e suíte de testes passando.
