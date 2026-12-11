# Design — Resolver conflitos de PR com claude-code-action

## Context

A action, no modo de menção, é instruída a não fazer merge nem rebase (docs/faq.md), então não resolve conflitos sozinha. No modo automação (com `prompt`), ela edita arquivos; o merge, o commit e o push ficam com passos de shell que controlamos. A saída `github_token` da action é o token do app do Claude quando instalado; push com ele dispara outros workflows (o `GITHUB_TOKEN` padrão não dispara).

## Approach

Job `find`: em `pull_request`, devolve o próprio PR se não for de fork; em `push` na `main`, lista com `gh pr list` os PRs abertos contra a `main` que não são de fork. Saída em matriz.

Job `resolve` (matriz por PR, `concurrency` por PR, `fail-fast: false`): checkout da branch do PR com histórico e `persist-credentials: false` (o extraheader do `GITHUB_TOKEN` não pode vencer o token do app no push; o repo é público, então o `git fetch` segue sem credencial); `git merge --no-commit --no-ff origin/<base>`; se limpo, `git merge --abort` e fim. Se houver conflito, lista os arquivos (`git diff --name-only --diff-filter=U`) falha (exit 1, sem chamar a API) se algum desses arquivos não existir no disco (removido/renomeado) ou for binário, e roda a action com prompt fixo, `--allowedTools Read,Edit,Grep,Glob` e `--disallowedTools Bash`. Depois, grep de marcadores nos arquivos em conflito com checagem explícita do código de saída (só `rc==1`, nenhum achado, segue; `rc==0` ou erro falha); senão `git add` só dos arquivos em conflito, `git commit --no-edit` e `git push` com `steps.claude.outputs.github_token`.

Permissões: `contents: write`, `pull-requests: read`, `id-token: write`.

## Decisions

- ADR-0059 reescrito: resolução automática de conflitos, sem @claude genérico.

## Risks and rollback

- Resolução semântica errada: o CI do Python roda de novo sobre o push e o merge continua sendo humano.
- Falso positivo: uma linha `=======` legítima em Markdown (setext/tabela) faz o job falhar e repetir o custo a cada execução.
- Nomes de arquivo com caracteres não ASCII aparecem escapados em `git diff --name-only`; o job falha sem enviar nada.
- Custo: só quando há conflito real; limite de gasto no Console.
- Com `persist-credentials: false`, o push usa só o token de saída da action; sem o app do Claude instalado ele pode falhar e nada é enviado; documentado.
- Conflito modify/delete (arquivo sem estágio 2 ou 3 no índice), rename ou binário cai na falha "resolva à mão", sem enviar nada, para não desfazer a remoção em silêncio.
- Rollback: apagar o workflow e revogar a chave.
