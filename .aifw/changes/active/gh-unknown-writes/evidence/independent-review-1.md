# Revisão independente, rodada 1 (commit e5557cf)

O Neon ficou indisponível para os dois revisores: resposta vazia no `aifw-security` e tempo esgotado no `aifw-adversary`. A revisão de segurança foi refeita pelo próprio subagente em modelo superior. A do adversário passou para a rodada 2, sobre o código já corrigido.

## Security

Modelo: Claude (fallback); conversation_id: n/a (Neon indisponível)

Método: cerca de 100 comandos classificados pelo hook num projeto temporário (`writes: allowlist`, `remoteMutation: branches`, `github` na allowlist), 83 deles comparados com o `shell.py` de `origin/main`. Nenhuma escrita do `gh` ou do `curl` foi executada.

### Achado provado

1. **O token do GitHub ainda sai por comandos classificados como leitura** (média). `gh config get oauth_token -h github.com` e `gh auth status --show-token=true` passavam sem pergunta e, com um token falso, o `gh` o mostrou. Contraria `REQ-AUTONOMY-GH-WRITES` ("mostrar o token deve ser negado").

### Ressalvas

1. `#` no meio de uma palavra esconde o resto da linha em `lex` (`echo a#b && gh pr merge 1` passa). Anterior ao diff, afeta qualquer comando.
2. `cat ~/.config/gh/hosts.yml` passa. Anterior ao diff.
3. `gh discussion comment <url> --delete --yes` apaga sem perguntar.
4. Mutação GraphQL vinda de arquivo (`gh api graphql -F query=@m.graphql`, `--input m.json`) passa como leitura. Anterior ao diff.
5. `irm <url> -Method: Post`, com espaço, passa. Forma rara.
6. `gh run rerun` de um workflow de deploy roda sem pergunta: risco aceito no ADR-0081.

Conferido sem problema: nenhum comando comparado ficou mais permissivo que na main, exceto `gh pr merge 1 --help`, que só mostra ajuda.

Resultado: reprovado

## Tratamento

O achado 1 e a ressalva 3 foram corrigidos nesta mudança. As ressalvas 1, 2 e 4 são anteriores ao diff e ficam para outra tarefa.
