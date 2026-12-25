# Revisão independente — hook-protections, rodada 1

Diff revisado: `origin/main...a004181`. As seções foram devolvidas pelos revisores em paralelo e gravadas pela sessão principal, resumidas sem mudar achado, severidade nem resultado.

## Security

Modelo: gemini-4-neon-high; conversation_id: 65932c52-4f22-4d78-be5e-ceb18ccfcd90. Conferido só por leitura; a trava de revisor negou a execução.

1. Média. Variável de segredo na tela passa em duas formas do PowerShell: `Write-Host "Token: $($env:GH_TOKEN)"` (também `echo "token: $(echo $GH_TOKEN)"` no bash) e `"key: $env:OPENROUTER_API_KEY"`. Esperado: negar.
2. Média. Escrita no S3 com opção antes dos caminhos, ou por stdin, não pede: `aws s3 cp --acl public-read a s3://b/a`, `aws s3 sync --exclude "*.map" dist s3://b`, `cat x | aws s3 cp - s3://b/x`.

Ressalvas: bloco julgado pelo estado do fim da linha; `.npmrc` por caminho relativo; `sls` pede no PowerShell; `echo "set \$GH_TOKEN first"` é negado; `wrangler dev src/deploy.ts` pede; `git checkout main 2>err.txt && git push` e `git checkout --conflict diff3 main && git push` não pedem.

Resultado: reprovado

## Adversário

Modelo: gemini-4-neon-high; conversation_id: f8a7ffa4-c6be-4445-9e01-c4d4b02c395e. Cada comando foi rodado no hook novo e no da `main`, em repositório temporário.

1. Alta. Um `&&` logo depois da troca faz o hook esquecer o lugar antigo, mesmo com o push depois de `;`, quebra de linha ou `||`. Sessão na main: `git checkout -b y && git add -A && git commit -m x; git push` deixou de pedir.
2. Alta. Subshell seguida de redirecionamento não devolve a pasta: `(cd <wt> && npm test) > log.txt && git push`, com a sessão na main, deixou de pedir; o inverso ganhou pedido.
3. Média. `if` e `||` descartam o lugar anterior: `if ...; then git checkout -b y && git add .; fi; git push` e `A || git checkout -b topic && git push` deixaram de pedir; `git checkout main || git checkout topic && git push` não pede.
4. Média. Blocos `{ }` e `$( )` recebem o estado do fim da linha: `{ git push; } && git checkout -b y && echo ok` deixou de pedir; o inverso ganhou pedido.
5. Média. `aws s3` de escrita passa com opção com valor antes do caminho, ou stdin.
6. Média. Pedidos de deploy indevidos: `sls` do PowerShell (`Select-String`), `wrangler d1 execute mydb --file migrations/001-delete-old.sql`, `wrangler tail api-deploy`, `wrangler dev src/publish.ts`, `az repos pr create`, `az boards work-item create`, `heroku local:run`, `aws --endpoint-url http://localhost:4566 s3 rm`.
7. Média. Variável de segredo: passam as formas do item 1 da Security e `echo $GITHUB_TOKEN` entre comentários com apóstrofo; são negados sem mostrar valor `echo "Defina \$OPENROUTER_API_KEY no .env"`, `echo 'use $GH_TOKEN'; gh api ... "$GH_TOKEN"`, `echo $X_API_KEY > /dev/null` e `Write-Host ([string]::IsNullOrEmpty($env:API_TOKEN))`.
8. Baixa. `git checkout main 2>err.txt && git push` não pede.
9. Baixa. `aifw validate` passa a bloquear projetos com `.pypirc` ou `.docker/config.json` versionados, porque `secrets.py` usa o mesmo `SECRET_FILE`; nada avisa.

Ressalvas: `cat "$USERPROFILE/.npmrc"` e `cd ~ && cat .npmrc` passam; `git worktree add ../w9 -b y && cd ../w9 && git push -u origin HEAD` e `cd "$(git rev-parse --show-toplevel)" && git push` ganham pedido; `npx wrangler publish --help` deixa de pedir; `design.md` não cita a emenda ao ADR-0090.

Resultado: reprovado
