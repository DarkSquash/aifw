# Revisão independente — rodada 1

Neon indisponível (`agy` sem resposta nas duas tentativas de cada revisor); revisão feita pelo Claude (fallback). Diff contra `origin/main` da2ec74.

## Security

- **S1 (média), regressão no PowerShell:** `Write-Output "ok"# don't` / `gh pr merge 1` / `# it's`, em três linhas. O PowerShell abre comentário no `#` colado a uma string fechada; a branch lia o apóstrofo como aspa e engolia o merge. Main: `git-remote` protegido; branch: `read-only`. Conferido com `Parser.ParseInput` do pwsh 7.
- **S2 (média):** `#` logo depois de `$(...)`, crase ou `$((...))` ainda esconde o resto da linha (`echo $(date)#b && gh pr merge 1`). Já existia na main, mas descumpre REQ-HOOK-COMMENT-START.
- **S3 (baixa):** `gh api graphql -f "$Q"`, `$ARGS` e `-f "$(cat q.txt)"` seguem como leitura, porque nenhum `query=` é visível. Descumpre REQ-HOOK-GRAPHQL-VISIBLE.
- Ressalvas: espaço escapado antes do `#`; consulta só em parte visível; `hosts.yml` por glob ou chaves; `cat cli/hosts.yml` de um projeto comum; `gh copilot -h`.

Resultado: reprovado

## Adversário

- **1 (média):** o mesmo que S2, e também `cd ~/C\ #/x && gh pr merge 1`.
- **2 (média):** o mesmo que S3, e consulta que começa escrita e termina em `$Q` ou `$(cat m.graphql)` (`# busca`, quebra de linha, `$Q`; `fragment F on User { login } $Q`).
- **3 (baixa):** `echo PR#1 it\'s ok` / `gh pr merge 1` / `echo it\'s done` era `opaque` na main e ficou `read-only`.
- **4 (baixa):** `gh copilot --help` passou a pedir, mas `copilot` é embutido no gh 2.101.
- **5 (baixa):** `hosts.yml` de uma pasta `cli/` ou `gh/` do projeto passou a ser negado, sem aviso no ADR; a varredura de segredos usa o mesmo padrão.
- Ressalvas: `query=$'...'` passou a pedir; os tópicos de ajuda (`gh environment --help`) passaram a pedir; `co` é alias padrão, redefinível; `cat ~/.config/gh/*.yml` segue leitura.

Resultado: reprovado
