# Revisão independente — claude-mention-action

## Adversário

### Escopo revisado

Escopo novo, só resolução de conflitos. Revisei `proposal.md` (Acceptance 1–7), `design.md`, `specs/github-claude-action.delta.yaml` (REQ-GHCLAUDE-CONFLICT, REQ-GHCLAUDE-SAFE), `change.yaml`, `.github/workflows/resolve-conflicts.yml` (não rastreado), `docs/decisions/ADR-0059-claude-mention-action.md`, o diff do `CHANGELOG.md` e `evidence/checks.txt`. A revisão anterior (`evidence/independent-review-1.md`) trata do escopo antigo e não foi considerada. Montei os experimentos em `C:/Users/DarkSquash/AppData/Local/Temp/claude/s/283521812291/scratchpad/adv/` (`t1.sh`, `t2.py`), fora do projeto.

### Achado 1: um merge com marcadores passa pela checagem e é enviado (alta)

- Onde: `.github/workflows/resolve-conflicts.yml`, último passo do job `resolve`, a linha `if grep -nE '^(<<<<<<< |=======$|>>>>>>> )' -- "${files[@]}"; then`.
- Spec violada: Acceptance 4 ("Se sobrar marcador de conflito, o job falha e não faz push") e REQ-GHCLAUDE-SAFE ("nem enviar commit com marcadores" / "nenhum push com marcadores").
- Cenário: o merge tem um conflito de conteúdo e também um caminho em conflito que não existe na árvore de trabalho. Um conflito rename/rename faz isso: o PR renomeia `a.txt` para `b.txt` e a main renomeia `a.txt` para `z.txt`. Nesse caso `git diff --name-only --diff-filter=U` lista `a.txt b.txt c.txt z.txt`, mas `a.txt` não existe no disco. O Claude deixa marcadores em `c.txt`, que é exatamente a falha que a checagem deveria pegar. O GNU grep encontra os marcadores e também dá erro no arquivo ausente, e por isso sai com código 2, não 0. O `if` lê o 2 como "sem marcador" e segue. O `git add -- "${files[@]}"` marca todos os caminhos como resolvidos (o ausente vira remoção), o teste de `--diff-filter=U` fica vazio, e então rodam o `git commit --no-edit` e o `git push`.
- Evidência: `t1.sh` executa o passo final como está no workflow:
  ```
  CONFLICT (rename/rename): a.txt renamed to b.txt in HEAD and to z.txt in main.
  CONFLICT (content): Merge conflict in c.txt
  U files: a.txt b.txt c.txt z.txt   (worktree: b.txt c.txt z.txt)
  grep: a.txt: No such file or directory
  c.txt:2:<<<<<<< HEAD ...
  grep rc=2 -> check passed
  add=0
  commit=0
  committed c.txt: x1 / <<<<<<< HEAD / PR / ======= / MAIN / >>>>>>> main
  ```
  No runner, o próximo comando é o push desse commit.
- Correção sugerida: tratar o código de saída explicitamente. Só seguir quando o grep devolver 1; com 0 ou 2, falhar. Por exemplo, `grep ... ; rc=$?; [ "$rc" -eq 1 ] || exit 1`. Outra opção é passar ao grep só os arquivos que existem (`-s` mais um filtro `[ -e ]`) e falhar quando ele devolver 0 ou 2.

### Achado 2: `change.yaml` ainda descreve o escopo antigo (baixa)

- Onde: `change.yaml`, linhas 4 (`title: Responder a @claude com claude-code-action`) e 8 (`summary: ... quando OWNER, MEMBER ou COLLABORATOR menciona @claude ...`).
- Cenário: o proposal, o ADR-0059 e o CHANGELOG foram reescritos para "só conflitos", mas o registro da mudança continua descrevendo o workflow de @claude que foi descartado. Esse é um artefato derivado que ficou para trás (AGENTS.md, "Alterações e efeitos relacionados"). Isso não afeta o comportamento.

### Ressalvas (sem prova completa, não reprovam)

1. O push provavelmente sai com o `GITHUB_TOKEN`, não com o token do app (Acceptance 5). O `actions/checkout` mantém `persist-credentials: true` por padrão e grava `http.https://github.com/.extraheader` com o `GITHUB_TOKEN`. Rodei `t2.py`, um servidor HTTP local, com `git push http://x-access-token:CLAUDE_APP_TOKEN@.../o/r.git` e esse extraheader ativo. A única requisição (`info/refs?service=git-receive-pack`) chegou com `Authorization` = `x-access-token:GITHUB_TOKEN_FROM_CHECKOUT`, e o token da URL nunca foi enviado. No GitHub esse token tem `contents: write`, então o push passa como `github-actions` e não redispara o CI, que é o objetivo da Acceptance 5. Não consegui verificar sem rede se a action, no modo automação, remove esse header (a v6 do checkout grava a credencial num arquivo incluído por `includeIf`, que um `git config --unset-all` local não alcança). Correção barata: `persist-credentials: false` no checkout. O repositório é público, então o `git fetch origin` do passo de merge continua funcionando.
2. Na CLI, `--allowedTools` autoaprova ferramentas, mas não remove as outras (Acceptance 3). Sem rede, não verifiquei se o modo automação da action acrescenta ferramentas padrão, como Bash/git. O prompt proíbe git, mas isso é só instrução.
3. O design diverge do workflow. O `design.md` fala em `git add -A` e `git diff --check`, e o workflow usa `git add -- <arquivos>` e grep. A versão implementada é a mais restrita. O `design.md` diz que "Sem o app ... o push sai com GITHUB_TOKEN", mas o comportamento da action sem o app não foi verificado (ela pode falhar na troca OIDC, e aí o passo de push nem roda).
4. Casos de borda que falham com segurança (o job falha e nada é enviado): caminho com caractere não ASCII ou especial (`core.quotePath` faz o `git diff --name-only` citar o nome, o grep e o `git add` não o encontram; hoje o repositório não tem caminhos assim), arquivo chamado `EOF` (fecha o heredoc do `GITHUB_OUTPUT`), e Markdown com sublinhado setext `=======`, que é falso positivo. Neste último caso, cada push na main e cada sincronização do PR pagam de novo uma chamada à API pelo mesmo conflito.
5. Em conflito de arquivo binário, a árvore fica com a versão do PR sem marcadores, o Claude não consegue editá-la e o workflow commita a versão do PR em silêncio, descartando a mudança da base.
6. Sem problema encontrado: não há `${{ }}` dentro de `run:` (tudo passa por `env:`); o nome da branch só entra em `with: ref:`, em variáveis de ambiente e no prompt (só quem escreve no repositório cria branch); não há laço (o push na branch do PR redispara `synchronize`, o merge sai limpo e não há chamada à API); o git suprime a credencial da URL nas mensagens de erro (`checks.txt`); fork fica de fora nos dois eventos; a concorrência é por número de PR.
7. O `actionlint` não foi rodado (`checks.txt`).

Resultado: reprovado
