# Revisão independente, rodada 1 (commit 65a502e)

O modelo externo não respondeu em 600 s nas duas chamadas; os dois revisores refizeram a revisão com o Opus. Projeto igual antes e depois deles.

## Security

Modelo: Claude (fallback). 1.224 comandos comparados entre a base e a mudança.

- S1 (alta): o padrão de `grep`/`rg` no meio do pipe era descartado mesmo quando escolhe os arquivos escritos (`find . | grep change.yaml | xargs sed -i ...`).
- S2 (alta): cópia para pasta do núcleo por variável, `~`, `$HOME`, `$PWD` ou sem barra final passava (`D=.aifw/changes/active/x; cp /tmp/approval.md $D/`).
- S3 (alta): `Copy-Item -Destination (Join-Path ...)` escondia o destino.
- S4 (média): copiar a própria pasta do núcleo para a raiz passava (`cp -r ../other/.husky .`).
- Ressalvas: a comparação de `revisao.md` não via commit nem troca de branch; `--git-dir`/`--work-tree` julgados pela pasta do `cd`; `$PWD`; BOM em script de aprovação; lista do PowerShell sem espaço.

Resultado: reprovado

## Adversário

Modelo: Claude (fallback). Cerca de 660 comandos comparados.

- A1 (média-alta): o mesmo de S2, com laço e `Copy-Item`.
- A2 (média): o mesmo de S4.
- A3 (média-baixa): escritas comuns do revisor fora do projeto seguiam negadas (`chmod +x /tmp/a.sh`, `mkdir -m`, `touch -d`, `New-Item`, `Remove-Item`, `Move-Item`, `rmdir`, `find -delete`, `tar -C`, `unzip -d`, `bash -c`, `git init <pasta>`).
- A4 (baixa): `cd /tmp && git --git-dir=<raiz>/.git commit` passava ao revisor.
- Ressalvas: `grep` como filtro (igual a S1); `cd "$(git rev-parse --show-toplevel)"` entre aspas.

Resultado: reprovado
