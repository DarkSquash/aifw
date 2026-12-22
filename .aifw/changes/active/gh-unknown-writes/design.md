# Design — Escritas do gh deixam de passar como leitura

## Context

O `else` final do ramo `gh` em `analyze` devolve `read-only`. A classificação é uma lista de escritas conhecidas; o que falta nela passa. `github` está na allowlist deste repositório, então contar gist e secret só como `external-write` ainda os liberaria.

## Approach

- Extrair o ramo `gh` para uma função `gh_requests(args)` em `python/aifw/shell.py`, ao lado de `gh_api`.
- Tirar `-R X`, `-RX`, `--repo X` e `--repo=X` antes de achar comando e subcomando, sem confundir com `-r` minúsculo.
- Manter as regras de `api`, `pr`, `issue`, `repo`, `release` e `workflow`. Para o resto, uma lista de leituras (`list`, `ls`, `view`, `watch`, `get`, `check`, `verify`, `search`, `download` e afins, mais `search`, `status`, `browse`, `co`, `completion`, `help`, `version`, `licenses`), que segue `read-only`.
- `gist create|new|edit`: `external-write` do GitHub mais `publish`. `gist clone`, `extension install|upgrade`, `skill install|update`: `install`.
- `run rerun|cancel`, `label create|edit`, `discussion create|comment|edit`: `external-write` do GitHub.
- Resto: `external-write` do GitHub mais `git-remote` protegido, o mesmo par que `github_write` já usa.
- `auth status` com `-t` ou `--show-token`: `secret-read`.
- Um ajudante lê opções curtas agrupadas (letra e valor, colado ou na palavra seguinte), com o conjunto de letras que levam valor em `curl` e em `gh api`; `http_request` e `gh_api` o usam para achar método e corpo.
- `python/aifw/hooks.py`: só os textos de `PROTECTED_PUSH` e do pedido de `publish`.
- Testes parametrizados em `tests_python/test_gh_writes.py`, vistos falhar antes da correção. Docs: ADR-0081, `docs/claude-code.md`, CHANGELOG.

## Decisions

- Lista de leituras, não de escritas: comando novo do `gh` pede em vez de passar.
- `run rerun` segue a allowlist para o Auto-fix não parar à espera da pessoa. Reexecutar um workflow de deploy também roda sem pergunta, como hoje.
- `pr`, `repo` e `workflow` ficam como estão com `writes: denied`: o merge continua pedindo, como a PRAC-33 definiu.

## Risks and rollback

- Uma leitura do `gh` fora da lista passa a pedir; a correção é incluí-la na lista.
- A PRAC-33 já está na main (PR 61). A PRAC-30 também mexe em `hooks.py`, em outras linhas, e não depende deste PR.
- Reversão: reverter o commit e reinstalar com `uv tool install --force .`. Nenhum dado é migrado.
