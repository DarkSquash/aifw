# Proposal — Remover o headroom do aifw

## Intent

O usuário conferiu que o app do Claude não usa o proxy headroom e pediu para tirá-lo do aifw (PRAC-45).

## Scope

- Opção `--headroom` do `aifw claude enable`, aviso do `aifw claude check` e limpeza do `aifw claude disable`.
- Testes, specs em vigor, template da skill `/aifw`, documentação, ADR-0086 e CHANGELOG.
- Limpeza das chaves que sobraram nas worktrees do aifw.

## Non-goals

- Desinstalar o headroom ou parar o proxy no PC.
- Mudar ADRs antigos (além da linha de status), mudanças arquivadas ou entradas anteriores do CHANGELOG.
- Mudar o mod `usage-band` do usuário, que mostra se o headroom está ligado.

## Acceptance

- Depois do archive, `git grep -i headroom` só acha histórico (ADRs, CHANGELOG e mudanças) e o teste que prova a rejeição de `--headroom`.
- `aifw claude enable`, `check` e `disable` não fazem requisição ao proxy nem leem ou gravam `.claude/settings.local.json`.
- `aifw claude enable --headroom on` falha como opção desconhecida.
- Nenhum `.claude/settings.local.json` das worktrees do aifw aponta para `127.0.0.1:8787`.
- Suíte, lint e gates passam.
