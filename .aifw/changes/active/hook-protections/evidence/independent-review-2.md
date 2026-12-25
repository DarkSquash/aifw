# Revisão independente — hook-protections, rodada 2

Diff revisado: `a004181..4f11849`. As seções foram devolvidas pelos revisores em paralelo e gravadas pela sessão principal, resumidas sem mudar achado, severidade nem resultado. Os achados da rodada 1 foram conferidos como corrigidos.

## Security

Modelo: gemini-4-neon-high; conversation_id: 353fe7a7-3813-4213-97a9-18fbb301ea2e. Só por leitura.

1. Baixa. `Write-Host "Key: $($env:OPENROUTER_API_KEY.Substring(0,8))"` passa; esperado negar.
2. Baixa. `wrangler triggers deploy` deixou de pedir e a `main` pedia; também `wrangler --env-file x.vars deploy`.

Ressalvas: crase antes da aspa de fechamento desalinha a leitura; negados sem mostrar valor `& "C:\Program Files\GitHub CLI\gh.exe" api user -H "Authorization: token $env:GH_TOKEN"`, `"$env:API_KEY" -ne ""`, `"len: $($env:API_KEY.Length)"`, `{ echo x; curl -H "A: $GH_TOKEN" url; }` e a continuação com crase cuja última linha é só o cabeçalho; `Set-Location (Resolve-Path ..\main); git push` esquece a pasta; texto do ADR sobre `.npmrc` relativo impreciso; `aws s3 cp --request-payer requester s3://b/f .` pede; formas raras `MSG="a b" echo $GH_TOKEN`, `(echo $GH_TOKEN) 2>/dev/null`, `aws --color off s3 rm`. Nenhuma expressão nova trava em entrada comum.

Resultado: reprovado

## Adversário

Modelo: gemini-4-neon-high; conversation_id: d2f7aa8d-a390-4091-9947-6b8138527863. Comandos rodados contra `origin/main` e `a004181`.

1. Média. `wrangler triggers deploy`, `wrangler --name my-worker deploy`, `wrangler --log-level debug deploy` e `wrangler --var A:1 deploy` ficaram mais livres que a `main`.
2. Média. Bloco `{ echo ...; curl com token; }` é negado sem mostrar nada, também depois de `||`.
3. Média. Crase ou `\` antes da aspa de fechamento desalinha as aspas: passam `git commit -m "fix `x`"; echo "$GH_TOKEN"` e, no PowerShell, `ls "C:\temp\" ; Write-Host "Token: $env:GH_TOKEN"`; são negados sem mostrar nada `echo "now: `date`" && curl -H "A: $GH_TOKEN" ...` e `Write-Host "Dir: C:\temp\" ; curl.exe -H "... $env:GH_TOKEN" ...`.
4. Baixa. `(echo $GH_TOKEN) 2>&1` e `(cd sub; echo $GH_TOKEN) 2>&1` mostram o token e passam.
5. Baixa. `cd && cat .npmrc` e `(cd ~ && cat .npmrc)` passam; `cd ~ && grep .npmrc .gitignore` é negado sem ler o arquivo.

Ressalvas: `aws s3 cp --request-payer` pede num download; `cd <pasta de trabalho fora da raiz> && cat .npmrc` é negado; grupos `az repos` e `az pipelines` excluídos inteiros; `design.md` cita só `||` onde o código e o ADR citam `||`, `|` e `!`. Tempo do hook sem problema: 0,13 s num script de 200 linhas.

Resultado: reprovado
