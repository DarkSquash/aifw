# ADR-0108: O hook libera ou nega em vez de perguntar

- Status: accepted; a detecção de `DROP` e `TRUNCATE` passou a valer para qualquer comando que não seja citação conhecida, e a política de permissões passou a ser autorização permanente nas regras do core, pelo [ADR-0111](ADR-0111-permission-policy-as-standing-approval.md)
- Date: 2026-12-28
- Impact: L2
- Change: `hook-no-prompts`, PRAC-81
- Altera: [ADR-0037](ADR-0037-agent-autonomy.md) (push protegido, sessão na nuvem, publicação e escrita fora da allowlist deixam de pedir), [ADR-0056](ADR-0056-ask-only-delete-install.md) (exclusão da raiz, de `.aifw` ou de `.claude` é negada), [ADR-0082](ADR-0082-gh-unknown-writes.md) (comando do `gh` desconhecido é negado), [ADR-0090](ADR-0090-ask-only-what-matters.md) (segredo citado roda; force sem lease é negado) e [ADR-0093](ADR-0093-hook-protections.md) (push que o hook não situa é negado), [ADR-0015](ADR-0015-claude-code-hooks.md) (impasse aberto nega o shell que altera), [ADR-0025](ADR-0025-approval-scope.md) (publicação deixa de pedir), [ADR-0049](ADR-0049-approval-by-project-card.md) (push, merge e allowlist não geram card), [ADR-0072](ADR-0072-fewer-permission-prompts.md) (`sftp`, `ssh -E` e `rsync --log-file` rodam), [ADR-0080](ADR-0080-deny-discussion-writes.md) (merge negado; publicação segue `writes`), [ADR-0084](ADR-0084-hook-comment-and-gh-gaps.md) (GraphQL em arquivo e alias são negados), [ADR-0094](ADR-0094-make-goals.md) (alvo de publicação do make roda)

## Contexto

Em tarefas longas, a pessoa aprova o plano e se afasta. Um pedido do hook no meio da execução para o trabalho até ela voltar.

## Decisão

A pessoa decidiu em 28/12/2026: o hook libera ou nega. Publicação e escrita externa rodam, salvo apagar em banco de dados, e o que pedia em Git e GitHub passa a ser negado. A negação traz o próximo passo do agente.

- Com `remoteMutation: branches`, são negados: push na branch padrão, de tags ou de várias branches, force push sem `--force-with-lease`, apagar branch remota, `gh pr merge`, push cujo destino o hook não sabe e comando do `gh` desconhecido ou que muda segredo ou configuração.
- Publicação (pacote, imagem, release, gist) e escrita em serviço fora de `spec.externalAllowlist` seguem `externalServices.writes`: `allowlist` roda, `human-approval` pede, `denied` nega.
- `DROP TABLE`, `DATABASE`, `SCHEMA` e `TRUNCATE TABLE` contam em qualquer comando, menos citação conhecida: qualquer busca ou leitura, inclusive encadeada por pipe, execução de teste, mensagem de `-m`, `git`, `gh`, `multica`, `sed`, `jq`, `tee`, `echo` gravado em arquivo e heredoc para Python ou JavaScript. O resto de exclusão em banco só conta em quem pode executá-la (clientes, ferramentas como `wrangler` e `supabase`, `ssh` e contêineres que nomeiam um deles). Em `bq`, `snowsql` e `heroku pg:psql` o banco conta sempre como remoto; em `mycli`, `sqlplus` e `cockroach sql` também, salvo destino localhost. `TRUNCATE`, `.drop()`, `dropDatabase()`, `dropdb` e `mysqladmin drop` são negados em qualquer banco. `DELETE`, os demais `DROP` e os comandos de exclusão do Redis são negados só em banco remoto, também na allowlist; destino em variável conta como remoto. Gerência (`neonctl`, `turso`, `pscale`, `gcloud sql`) e `DELETE` por HTTP em serviço de banco conhecido são negados.
- São negados: excluir a raiz do projeto, uma pasta que a contenha, `.aifw` ou `.claude` inteiras, também por `rsync --delete` ou `--remove-source-files`; `dd`, `format`, `mkfs` e `shred`; sessão na nuvem; comando de shell que altera algo durante impasse `OPEN` ou `HUMAN_REVIEW`.
- `gh release delete` e `delete-asset` são negados.
- Com impasse aberto, os testes e `aifw validate` que o projeto reconhece rodam, sem redirecionar para arquivo nem pedir reescrita (`-u`, `--updateSnapshot`, `--snapshot-update`, `--fix`, `--write`).
- Mostrar o segredo na tela é leitura, negada: `cp`, `mv`, `ln` ou `install` para `/dev/stdout`, `dd`, `tee < .env`, `openssl` quando mostra chave ou conteúdo na tela (`enc`, `base64`, `rsa`, `ec`, `pkey`, `pkcs8`, `pkcs12`, também com `-text`; não com saída redirecionada, `-out` ou `-pubout`) e `curl file://`. `git commit -F` ou `--file` e `git tag -F` com o segredo, junto de `git push`, são negados.
- Escrita na API do GitHub com o host em variável é julgada pelo caminho `/repos/...`.
- Comando que só cita um arquivo de segredo roda. Na mesma chamada que publica ou escreve fora da máquina, ou entrega o arquivo a um CLI de hospedagem (`vercel`, `netlify`, `fly`, `heroku`, `railway`, `wrangler`, `supabase`, `eas`, `kubectl`, `firebase`, `aws`, `gcloud`, `az`, `helm`) quando um verbo que envia (`create`, `put`, `update`, `set`, `add`, `import`, `push`, `deploy`, `apply`, `replace`, `upload`, `install`, `upgrade`, `bulk`) está no comando (em `cp`, `mv`, `sync` e `scp`, só com o segredo como origem local), é negado, e também num `git add`, `stage` ou `commit <arquivo>` junto de `git push`. O `@arquivo` do `curl` conta como citação. A chave de identidade do `ssh`, `scp`, `rsync` e `curl` (`-i`, `--key`, `--cert`) não conta como segredo enviado.
- Projetos novos nascem com `productionDeployment: denied`.
- Continuam pedindo: `installs: ask`, `commits: ask`, `mcpServers.ask`, `protectedPaths`, valores `human-approval`, a política ilegível e o erro do próprio hook.
- Dados `confidential` ou `restricted` e `destructiveChanges: denied` mantêm a decisão que tinham; `writes: denied` passa a negar também a publicação.

Não há chave nova. `remoteMutation: autonomous` libera o Git remoto e `human-approval` pergunta. O Merger não é afetado: roda sem checkout, fora de um projeto com aifw, onde o hook não age.

## O que o hook não vê

Só conta o que está escrito no comando. Exclusão dentro de arquivo `.sql`, de migração (`prisma`, `alembic`, `drizzle-kit`), de script Python ou JavaScript ou por conector MCP roda como antes.

## Riscos aceitos

- `ssh`, `curl -X POST` e `DELETE` para qualquer servidor rodam sem confirmação, salvo exclusão em banco de dados.
- `UPDATE` em banco remoto roda e sobrescreve dados.
- Um pacote publicado não volta atrás.
- `gh release create` cria uma tag, embora o push de tag seja negado.
- A allowlist deixa de limitar escrita em dados `public` e `internal`.
- A regra vale para todos os projetos. Sem Multica, quem mergeia é a pessoa, no GitHub ou no terminal dela.
- Heredoc para Python ou JavaScript não é julgado: é o jeito comum de editar arquivos.
- `scp -r ~/.ssh` não é visto como envio de segredo.
- A lista de CLIs e verbos de envio é finita: outros programas (`gsutil`, `rclone`) e formas raras (`kubectl exec -i ... < .env`, `import-certificate`) passam, e algumas raras são negadas à toa (`aws s3 cp` de um `.env` com `--endpoint-url` no fim).
- `PGHOST` e o host posicional do `cqlsh` contam como banco local.

## Reversão

Reverter o PR. Não há dado a migrar.
