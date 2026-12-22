# Revisão independente — gh-unknown-writes

Rodada 2, sobre o commit `3b5e50b`. A rodada 1, reprovada pelo achado do token, está em `evidence/independent-review-1.md`. O Neon ficou indisponível nas duas chamadas da rodada 1; os subagentes revisaram eles mesmos, em modelo superior.

## Security

Modelo: Claude (fallback); conversation_id: n/a (Neon indisponível)

29 comandos classificados pelo hook num projeto temporário; o `gh` real só rodou leituras com configuração e token falsos. 524 testes do hook passaram.

- Achado da rodada 1 resolvido: `gh config get oauth_token` (em qualquer posição, dentro de `$(...)`, `curl` ou `bash -c`) e `gh auth status --show-token=true` são negados.
- `gh discussion comment --delete` pede confirmação e é negado com `writes: denied`.
- Achados novos: nenhum.
- Ressalva baixa: `gh discussion comment 1 --delete=true` ainda passava.

## Adversário

Modelo: Claude (fallback); conversation_id: nenhum (Neon indisponível)

Cerca de 280 comandos classificados pelo hook inteiro em `origin/main` e na branch, com a política deste repositório. `test_gh_writes.py`: 178 passaram.

- Achados provados: nenhum. Nenhuma escrita realista que pedia passou a ser liberada.
- Ressalvas baixas:
  1. `gh discussion comment 1 --delete=true` passa.
  2. `gh -h`, `gh run -h` e grupo sem subcomando passaram a pedir, embora só imprimam ajuda.
  3. `gh codespace ports` passou a pedir (risco aceito no design).
  4. `gh run rerun 1 && git commit` passou a pedir, e a frase do commit misto em `docs/claude-code.md` induz a erro.
  5. `curl <url> -TimeoutSec 10` no Windows PowerShell 5.1 passou a pedir.
  6. Anterior ao diff: `curl -# -d x <url>` passa, porque o leitor de shell trata o `#` como comentário.
  7. Anterior ao diff e documentado no ADR-0079: a trava de leitura do `multica.md` não vê `gh pr -R o/r create`.

## Tratamento das ressalvas

`--delete=true`, a ajuda por `-h`, o grupo sem subcomando e a frase da documentação foram corrigidos depois desta rodada. A leitura do `#` pelo hook, o `hosts.yml` e a mutação GraphQL vinda de arquivo são anteriores ao diff e ficam para outra tarefa. As demais são risco aceito.
