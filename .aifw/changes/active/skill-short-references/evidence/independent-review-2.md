# Revisão independente, rodada 2

## Adversário

Modelo: Claude (fallback). Só o diff da correção da rodada 1.

Os três achados da rodada 1 foram corrigidos nas formas relatadas. A correção trouxe três defeitos novos:

- A. Provado, média: `gh pr create -H feat -B main --title t --body b` passa sem leitura, porque os argumentos vão para minúsculas e o `-H` (`--head`) é lido como ajuda.
- B. Provado, média: linhas que o leitor de shell não entende passam sem leitura: PowerShell com continuação por crase em número ímpar (``gh pr create `⏎ --title t``) ou here-string com apóstrofo; Bash com `'Don'\''t crash'` ou `"say \"don't\" now"`.
- C. Provado, baixa: citar o comando entre crases escapadas dentro de aspas duplas é negado (``git commit -m "docs: \`aifw spec archive x\` exige leitura"``).

Ressalvas: `bash -c '...'`, `gh pr new` e `gh pr -R o/r create` não são vistos pela regra; "Nunca tente contornar essa exigência" saiu do item de aprovações humanas, e o `rule-map.md` e o `intake-impasse.md` ainda apontam para ele.

Resultado: reprovado
