# Revisão independente — claude-mention-action

## Adversário

### Escopo revisado

- `.github/workflows/claude.yml` (novo), `docs/decisions/ADR-0059-claude-mention-action.md` (novo), `CHANGELOG.md` (diff).
- Contra `proposal.md` (Acceptance 1–5), `design.md` e `specs/github-claude-action.delta.yaml` (REQ-GHCLAUDE-TRIGGER, REQ-GHCLAUDE-RESTRICT).

### O que tentei quebrar

- Acceptance 1 / REQ-GHCLAUDE-TRIGGER: os quatro gatilhos (`issue_comment` created, `pull_request_review_comment` created, `pull_request_review` submitted, `issues` opened/assigned) estão no `on:` e cada um tem um ramo no `if` com `contains(..., '@claude')`; `issues` cobre título e corpo. Revisão sem corpo (`review.body` nulo) dá `contains(null, ...)` falso, sem erro.
- Acceptance 2 / REQ-GHCLAUDE-RESTRICT: os quatro ramos exigem `author_association` em `["OWNER","MEMBER","COLLABORATOR"]` do objeto certo (`comment`, `review`, `issue`). Sem o par menção+associação o `if` é falso e o job nem é agendado, logo nenhum secret é lido nem a API chamada.
- Acceptance 3: a única chave é `${{ secrets.ANTHROPIC_API_KEY }}`; nenhum valor literal no diff.
- Acceptance 4: não há `allowed_non_write_users`, `allow_fork_prs` nem `show_full_output`; `actions: read` está no token, como `additional_permissions` exige; `id-token: write` presente.
- Acceptance 5: YAML lido com `yaml.safe_load` (chaves `name`, `on`, `jobs`; 4 eventos). Testes que leem docs/CHANGELOG/.github (`test_agent_autonomy`, `test_audit_features`, `test_context`, `test_third_audit`): 200 passed. `aifw spec validate claude-mention-action --json`: pass, sem findings. `aifw map check`: current.
- Artefatos ligados: cabeçalho do ADR-0059 no mesmo formato do ADR-0058; não há índice de ADRs a atualizar; CHANGELOG em "Não lançado / Adicionado".

### Achados

Nenhum achado provado.

### Ressalvas

1. Acceptance 4 diz "permissões mínimas do exemplo oficial". O workflow dá `contents/pull-requests/issues: write` ao `GITHUB_TOKEN`. Não consegui ler o `examples/claude.yml` da action nesta sessão (acesso de rede negado ao revisor) para confirmar que o exemplo v1 usa write e não read. Se o exemplo usar `read` (a escrita passa pelo token do app via `id-token`), o workflow concede mais que o mínimo. Sem prova, não reprova.
2. `issues: assigned` checa a associação do autor da issue, não de quem atribuiu: uma issue de OWNER com "@claude" no corpo volta a disparar o job a cada atribuição, e cada disparo custa API. Isso segue o exemplo oficial e o critério 1, mas vale saber.
3. `contains` em expressão do GitHub não diferencia maiúsculas e casa substring (`@Claude`, `x@claude.ai`). O job pode subir num runner sem menção real; a action confere a frase de gatilho antes de chamar a API, então o custo fica em minutos de runner.
4. `actionlint` não foi rodado (não instalado), nem por quem implementou nem por mim; a suíte completa de 3015 testes não foi rodada por mim (só os 4 arquivos que tocam docs/CHANGELOG/.github), já que o diff não altera Python.
5. `actions/checkout@v6` aqui e `@v4` no `ci.yml`: inconsistência de versão, sem efeito no critério.
