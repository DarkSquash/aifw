# Design — Menos pedidos de permissão do hook

## Context

`evaluate` marca o commit como `mixed` quando outro item da linha não é commit, git-local, read-only, signing ou git-remote (hooks.py, "mixed"). Hoje `gh pr create` (external-write github), o `filesystem-write guarded` que o shell acrescenta ao force push e `ruff check` (programa desconhecido) tornam o commit misto. ssh vira `external-write` com `service="remote-host"`, que nunca está na allowlist. O revisor tem Write liberado fora do projeto, mas a mensagem só diz "temporary folder" e ele tenta via Bash.

## Approach

1. hooks.py: não tornam o commit misto os itens com a marca `beside_commit` (só `gh pr` e `gh issue`, exceto `checkout`) e o `filesystem-write` com `guarded` quando a mesma linha tem um `git push` (marca do force push; o push é julgado à parte). Outros `external-read`/`external-write` (`curl -o`, `wget`, `gh release download`, `gh pr checkout`) continuam tornando o commit misto. Sem outra mudança nas regras de cada item.
2. shell.py: `ruff check` sem `--fix*`/`--unsafe-fixes`/`--add-noqa`/`--output-file`/`--config`/`--watch` e `ruff format` com `--check` ou `--diff` (sem `--config`) são `read-only`.
3. shell.py: ssh/scp/sftp/rsync extraem o host (destino depois das opções; sem `user@`, `:porta`, `:caminho`); se o host for nome na allowlist recebida pelo `analyze`, o `service` é esse nome; senão continua `remote-host`. scp/rsync com destino local continuam pedindo.
4. aifw.yaml: `linucao` em `spec.externalAllowlist`.
5. Mensagem do revisor e templates dos revisores: "para arquivos temporários, use a ferramenta Write fora do projeto". Skill: commit em chamada própria, push e PR podem vir na mesma linha.
6. ADR-0072, docs/claude-code.md (se citar), CHANGELOG, testes.

## Decisions

- Não liberar Bash de escrita do revisor: o destino de `$P` não é legível pelo hook.
- Allowlist por nome do host SSH (alias do ~/.ssh/config), igual aos outros serviços.

## Risks and rollback

- Risco: ssh para host da allowlist roda qualquer comando remoto (inclusive sudo) sem perguntar; aceito pela pessoa para o linucao.
- Rollback: reverter o commit da mudança e tirar `linucao` da allowlist.
