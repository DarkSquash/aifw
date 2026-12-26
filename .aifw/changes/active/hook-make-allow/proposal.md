# Proposal — Hook: make roda sem pedir, exceto alvos de publicação e deploy

## Intent

O usuário escolheu em 2026-12-24 que `make` rode sem pedir, exceto `make publish`, `make deploy` e parecidos, e que o leitor de Makefile saia do hook (PRAC-56). Não foi achado uso real de `make` nas sessões, e o leitor custa cerca de 270 linhas no núcleo do hook, mais os testes.

## Scope

- `make`, `gmake` e `mingw32-make` são julgados só pelo nome dos alvos na linha de comando.
- Sai o leitor de Makefile de `indirect.py`, com os testes que só cobrem ele.
- Saem de `shell.py` a entrada `assess verdict` de `APPROVALS` e `record_verdicts` de `APPROVAL_CODE`: o comando e a função não existem desde o ADR-0088.
- ADR-0094, emenda no ADR-0034, spec, documentação, CHANGELOG e gerados.

## Non-goals

- Mudar a leitura de scripts de shell, Python, Node, PowerShell e `package.json`.
- Mudar o que conta como verificação no log da sessão (`make test` continua contando, ADR-0089).

## Acceptance

1. `make`, `make test`, `make build` e `make -C sub all` rodam sem pedir, qualquer que seja o conteúdo do Makefile.
2. Um alvo com `publish` ou `deploy` em qualquer parte do nome, ou `release`, `push`, `upload` ou `destroy` como palavra, pede confirmação (`make deploy-prod`, `make docker-push`, `make -C app publish`), também dentro de um script ou de `npm run`.
3. Valor de opção ou de variável não é alvo: `make -C deploy test` e `make ENV=deploy test` não pedem. Limite: o que vem logo depois de `$(...)` ou crases (o resto da palavra ou a palavra seguinte, mesmo uma opção) conta como alvo e pode pedir a mais.
4. A comparação em lote com a `main` só mostra decisões mais livres em comandos `make` e em `aifw assess verdict`, que não existe mais.
5. Os outros scripts lidos pelo hook têm a mesma decisão de antes.
