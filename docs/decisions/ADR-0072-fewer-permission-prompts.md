# ADR-0072: Menos pedidos de permissão do hook

- Status: accepted; o commit misto sob `commits: allow` passou a ser negado pelo [ADR-0078](ADR-0078-review-delays.md); o commit misto saiu no [ADR-0090](ADR-0090-ask-only-what-matters.md); apagar arquivo do AIFW deixou de pedir pelo [ADR-0090](ADR-0090-ask-only-what-matters.md); mais arquivos e variáveis de segredo são negados pelo [ADR-0093](ADR-0093-hook-protections.md); alterado em parte pelo [ADR-0096](ADR-0096-hook-acts-not-mentions.md); host fora da allowlist, `scp` e `rsync` com destino local, `rsync --log-file` e `--write-batch`, `sftp` e `ssh -E` passaram a rodar com `externalServices.writes: allowlist`; `rsync` que apaga `.aifw` ou `.claude` é negado, pelo [ADR-0108](ADR-0108-hook-allows-or-denies.md)
- Date: 2026-12-18
- Impact: L2
- Change: `fewer-permission-prompts`

## Contexto

Em 18/12 o hook gerou 11 pedidos de permissão evitáveis (7 de commit "misto", 3 de ssh no linucao, 2 de apagar arquivo do AIFW) e 10 bloqueios de revisor que tentavam gravar o pacote de revisão no temporário via Bash. A pessoa aprovou reduzir os três primeiros tipos.

## Decisão

1. O commit deixa de ser "misto" por itens com a marca `beside_commit` (só `gh pr` e `gh issue`, exceto `checkout`) e pelo `filesystem-write` com `guarded` que o shell acrescenta ao force push, quando o mesmo comando tem o `git push` (julgado à parte). `curl -o`, `wget`, `gh release download`, `gh pr checkout`, redirecionamento, `rm` e programa desconhecido continuam tornando o commit misto.
2. `ruff check` sem `--fix`/`--unsafe-fixes` e `ruff format --check|--diff` são leitura.
3. `ssh`, `scp` e `rsync` cujo host (sem usuário, porta ou caminho) é um nome da `spec.externalAllowlist` viram escrita externa nesse serviço; outro host continua `remote-host`. `linucao` entra na allowlist deste repo.
4. A negação de shell que escreve a um revisor orienta usar a ferramenta Write fora do projeto; os quatro revisores trazem a mesma orientação. A skill `aifw-workflow` traz só "commit em chamada própria".

## Consequências

- rsync com `--remove-source-files`, `--log-file`, `--write-batch` ou `--only-write-batch` (e prefixos), todo `sftp` (sem terminal, ele só age por `-b`, pipe ou heredoc, e o `get` grava na árvore), `ssh -E` e `ruff check` com `-o`/`-w` em grupo (`-qo f`) continuam pedindo.
- `spec.externalAllowlist` também vale como nome de host SSH: um alias `github` no `~/.ssh/config` seria liberado.

- Um ssh para host da allowlist roda qualquer comando remoto (inclusive sudo) sem perguntar; risco aceito pela pessoa para o linucao.
- Com host da allowlist, `-o Hostname=`, `-o ProxyCommand`, `-F`, `-J` e `-W` (e `-e`/`--rsh` no rsync) mudam o destino real e rodam sem perguntar; aceito, porque o hook guarda contra erro, não contra forja.
- scp e rsync com destino local (que escrevem na árvore do projeto) continuam pedindo, mesmo com o host na allowlist; `ruff check` com `--add-noqa`, `--output-file`, `--config` ou `--watch` não é leitura.
- Apagar arquivo do AIFW e Bash de revisor que escreve continuam pedindo/negados: o hook não lê o destino de `$VAR`.

## Reversão

Reverter o commit da mudança e tirar `linucao` da allowlist.
