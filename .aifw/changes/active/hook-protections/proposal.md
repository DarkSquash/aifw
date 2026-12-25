# Proposal — Proteções do hook

## Intent

Fechar cinco pontos em que o hook deixa passar o que a documentação diz que ele pede ou nega (auditoria PRAC-50, itens 2, 5, 6, 7 e 8), sem criar pedidos novos no trabalho comum.

## Scope

- Push julgado pela branch e pela pasta em que ele vai rodar: `git checkout`, `git switch`, `cd` e `git -C` na mesma linha contam.
- Mais arquivos de segredo negados: `.netrc`, `_netrc`, `.pypirc`, `.git-credentials`, `.aws/credentials`, `.claude/.credentials.json`, `.docker/config.json` e o `.npmrc` da pasta do usuário.
- Mostrar na tela uma variável com nome de segredo é negado.
- Deploys e mudanças em produção que o hook não conhece passam a pedir: Wrangler, Railway, Supabase remoto, `prisma migrate deploy`, AWS, Azure, Heroku, EAS, Pulumi, CDK e Serverless.
- Uma barra invertida no fim de um comentário não junta a linha seguinte.
- A documentação passa a dizer que `externalServices.writes: denied` não alcança conectores MCP, e que `mcpServers.deny` e `ask` são o controle deles.

## Non-goals

- Pedir confirmação em chamadas MCP.
- Negar o `.npmrc` do projeto, que costuma ser versionado sem segredo.
- Pedir em banco local (`supabase db reset`, `prisma migrate dev`) ou em prévia.
- Perseguir formas deliberadas de contornar o hook (ADR-0034, ADR-0037).

## Acceptance

1. Com a sessão numa branch de trabalho, `git checkout main && git push`, `git switch main && git merge x && git push`, `git checkout main; git push origin HEAD`, e, de uma worktree, `git -C <principal na main> push` e `cd <principal na main> && git push` pedem.
2. Push de branch de trabalho não ganha pedido: `git checkout -b x && git push -u origin x`, `git switch feat && git push`, `cd <worktree> && git push`, `git -C <worktree> push origin feat` e `git checkout -- arquivo && git push` rodam.
3. Quando a pasta ou a branch não se resolve (variável, `git checkout -`), um push com destino explícito para branch de trabalho roda, e um push sem destino pede com o motivo.
4. Ler um arquivo da lista nova é negado pela ferramenta Read e pelo shell; `cat .npmrc` no projeto roda.
5. `echo $OPENROUTER_API_KEY` e `$env:OPENROUTER_API_KEY` são negados; `echo ${OPENROUTER_API_KEY:+sim}`, `printf %s "$GH_TOKEN" | gh auth login --with-token` e `echo $CACHE_KEY` não são.
6. Os deploys do escopo pedem, também por `npx`; `wrangler deploy --dry-run`, `wrangler dev`, `supabase db reset` local e `aws s3 ls` não pedem.
7. `ls # a\` seguido de `git push origin main` pede; continuação fora de comentário segue juntando as linhas.
8. Na comparação em lote com a `main`, só ficam diferentes os casos do escopo, todos mais rígidos, com duas exceções que vêm dos critérios 2 e 6: `wrangler deploy --dry-run`, que pede desde a PRAC-51, e, com a sessão na branch padrão, o push ligado por `&&` a uma troca para branch ou pasta de trabalho (`git switch -c x && git push`) ou que nomeia a pasta de trabalho (`git -C <worktree> push`), que hoje pede porque o hook olha a branch errada. Nos comandos reais gravados nas sessões, o número de pedidos novos é medido e relatado.
