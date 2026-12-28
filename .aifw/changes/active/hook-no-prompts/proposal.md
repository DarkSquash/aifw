# Proposal — Hook libera ou nega em vez de perguntar

## Intent

Em tarefas longas, a pessoa aprova o plano e se afasta (PRAC-81). Um pedido do hook no meio da execução para o trabalho até ela voltar. O hook passa a liberar ou negar; a negação diz ao agente como seguir.

## Scope

Pedido da pessoa (28/12/2026):

1. Escrita em serviço externo fora de `spec.externalAllowlist` roda, com `externalServices.writes: allowlist`, salvo apagar em banco de dados, que é negado (pedidos de 28/12, 22h44 e 22h47 UTC). Consultar, inserir e alterar rodam.
2. Com `remoteMutation: branches`, tudo o que hoje pede em Git e GitHub é negado: push na branch padrão, de tags ou de várias branches, force push sem `--force-with-lease`, apagar branch remota, `gh pr merge`, push cujo destino o hook não sabe e comando do `gh` desconhecido ou que muda segredo ou configuração.
3. Publicação (pacote, imagem, release, gist) roda sem perguntar.

Recomendado, para o objetivo dela valer:

4. Deploy de produção: projetos novos nascem com `productionDeployment: denied`.
5. Excluir a raiz do projeto, uma pasta que a contenha, `.aifw` ou `.claude` inteiras; `DROP`/`TRUNCATE` e `dd`, `format`, `mkfs`, `shred`: negar.
6. Comando que só cita arquivo de segredo: roda. Na mesma chamada que publica ou escreve fora da máquina: negado. O `@.env` do `curl` passa a contar como citação.
7. Sessão na nuvem: negar.
8. Comando de shell que altera algo durante impasse `OPEN` ou `HUMAN_REVIEW`: negar.
9. Erro do próprio hook: continua perguntando.

Ressalvas do Merger no PR 93: duas docstrings desatualizadas, a forma `PAGER=x env -iS ''` citada no ADR-0105 e o teste da decisão de `git config` na sessão principal.

## Non-goals

- O hook só vê o que está escrito no comando: exclusão dentro de arquivo `.sql`, de migração (`prisma`, `alembic`, `drizzle-kit`), de script Python ou JavaScript ou por conector MCP roda como hoje.
- `DELETE` em banco nesta máquina: livre. `DROP` e `TRUNCATE` seguem o item 5, em qualquer banco.
- Dados `confidential` ou `restricted`: publicação e escrita externa seguem negadas.
- Chaves que a pessoa liga para perguntar (`installs: ask`, `commits: ask`, `mcpServers.ask`, `protectedPaths`, valores `human-approval`) seguem perguntando. `destructiveChanges: human-approval` é a exceção: os destrutivos do item 5 são negados.
- `.aifw/permissions.yaml` deste repositório não muda: tocá-lo sobe o impacto para L3 e o merge passaria à pessoa. Dois comentários dele ficam desatualizados, e a chave `opaqueCode` continua lá.

## Acceptance

- Nenhum caso dos itens 1 a 8 devolve `ask` com a política de projeto novo.
- Toda negação nova traz o próximo passo do agente.
- Na comparação com a `main`, só passa de `ask` para livre o que está nos itens 1, 3 e 6; nada passa de `deny` para livre; de livre para `deny`, só exclusão em banco remoto e segredo enviado para fora.
- O Merger continua mergeando: ele roda sem checkout, fora de um projeto com aifw, onde o hook não age.
