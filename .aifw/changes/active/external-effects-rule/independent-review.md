# Revisão independente — external-effects-rule (L3, PRAC-81)

O resumo de cada rodada está em `evidence/independent-review-1.md` a `independent-review-4.md`.

## Security

Modelo: gemini-4-neon-medium; conversation_id: 0b5db85b-3132-430b-afdd-82a02509fe37 (rodada 4, e65f877 e 31df02e)

Rodadas 1 a 3 com achados provados, todos corrigidos: o texto do core afirmava mais do que o hook fazia; `DELETE` por `bq`, `snowsql` e `heroku pg:psql` rodava; `openssl rsa -noout -text` mostrava a chave; buscas por `DROP TABLE` eram negadas; testes que gravam rodavam com impasse aberto; `gh pr close --delete-branch`, `vercel --target=production`, `vercel promote`, `netlify deploy -p` e `bq rm` rodavam; a troca de `> /dev/null` por `-out /dev/null` escondia o destino de outro comando. Na rodada 4 não houve achado provado.

## Adversário

Modelo: gemini-4-neon-medium; conversation_id: 9923dccb-887b-419c-ab5d-4e064002e054 (rodada 4, e65f877 e 31df02e)

Rodadas 1 a 3 com os mesmos grupos de achados, mais: `openssl` com saída redirecionada ou `-pubout` negado, e Constitution e `core.yaml` dizendo coisas diferentes sobre apagar dados. Todos corrigidos. Na rodada 4 não houve achado provado; ele apontou `openssl ... > /dev/null` negado e `vercel --local-config x promote` rodando.

## QA

Conferido até c400897, base origin/main a466bd6. Não há `docs/project-blueprint.md`, então não há linha `Mapa:`.

### Verificação

- Na rodada anterior (31df02e): 2.541 testes ligados ao diff passaram, 0 falhas; `aifw validate`, sem `--write`, bloqueava só pela falta deste arquivo, com `human-approval`, `build`, `lint` e os demais passando; `spec validate` e `spec analyze` passaram, com 18 de 18 cenários verificados.
- Neste diff (31df02e..c400897): em `python/` e nos testes só mudaram comentários. `test_no_prompts.py`, 676 passaram; `ruff check` passou.
- Comparação por política refeita com script avulso, fora do repositório: 3.506 strings dos testes, cinco políticas, `main` contra a branch. 45 `deny` para livre, todos com `destructiveChanges: denied` e todos citação de SQL; nenhum `deny` para `ask`.

### Critérios de aceitação

| Critério | Evidência |
|---|---|
| Constitution §9 e `core.yaml` iguais à proposta e coerentes | comparação de texto: os três trechos batem |
| Nenhum `deny` da `main` fica livre, salvo citação | `evidence/compare-main.md` e a comparação acima |
| Exemplos dos defeitos negados, usos comuns rodam | `test_the_merge_review_findings` (`MERGE_DENIED`, `MERGE_RUNS`), nas duas políticas de `destructiveChanges`; impasse em `test_an_open_impasse_lets_the_project_s_checks_run` |
| `permissions.yaml` antigo, com `opaqueCode`, válido | o schema aceita a chave; o teste de chaves antigas em `test_hooks.py` passa |

### Constitution §15

| Exigência | Onde |
|---|---|
| RFC e motivação | `proposal.md` |
| Alternativas e riscos | `proposal.md`, ADR-0111, `threat-model.md` |
| ADR aprovado por humano | ADR-0111 e `approval.md` (ver Notas) |
| `core.yaml`, schemas e testes em sincronia | `core.yaml` 1.1.0; nenhum schema precisava mudar; `test_governance` passa |
| Migração | `migration.md`, `docs/migrations.md` |
| Suíte integral e gates | gates passam; a suíte integral é do CI do PR |

### Textos em vigor

Procurados no projeto todo: "SQL só conta", "em qualquer outro é citação", "only cite", "allowlist do projeto", "irreversível", "impasse" junto de teste, "pr close", `opaqueCode` e `productionDeploy`, em docs, README, HOW_TO_USE, templates, specs aceitas, schemas, código, testes e ADRs.

Os achados da rodada anterior fecharam:

- O comentário de `python/aifw/shell.py` sobre os clientes de banco e o de `tests_python/test_no_prompts.py` dizem a regra atual.
- `docs/impasse-prevention.md` traz a exceção dos testes que gravam.
- As duas tarefas estão `done`, o CHANGELOG do ADR-0111 traz "Atenção ao atualizar" e a Reversão do ADR-0111 está correta.

### Ressalvas

- `vercel --local-config x promote <url>` não é reconhecido como deploy de produção e roda, com `productionDeployment: denied` (conferido com `evaluate` da branch; `vercel promote <url>` é negado). A opção com valor fora da lista de `deploy()` em `shell.py` esconde o subcomando. Pelo texto do core, a regra continua valendo para o agente.

### Notas

- Para a pessoa, antes do merge: o texto do core mudou em relação ao aprovado no plano (e7f6bba).
  - Antes: dados `confidential` ou `restricted` "nunca saem para serviço fora da allowlist". Agora: o projeto "só escreve" em serviço da allowlist e não publica; push e deploy seguem as próprias chaves.
  - Antes: a política "nunca autoriza sozinha" apagar dados remotos, reescrever o histórico remoto, mudar a branch padrão ou produção. Agora: a política padrão não libera esses casos, e só a pessoa muda isso; `--force-with-lease` em branch de trabalho roda.
  - Agora o texto diz que o hook aplica as regras aos comandos que reconhece.
  - A garantia ficou mais fraca que a aprovada.
- O ADR-0111 não tem linha própria de aprovação. O registro humano é o "sim" do plano (29/12/2026, 01:41 UTC), anterior ao texto final; o merge pela pessoa o confirma.
- `.aifw/charter.yaml` diz `productionDeploy: approval-required`, e este repositório agora grava `denied`, mais restrito.
- `openssl rsa -in key.pem > /dev/null` é negado; é o lado conservador, fixado em teste.
- Standards, juízo: `CITERS` e `WRAPPED_CITERS` são listas quase iguais em `shell.py` (Duplicated Code); `MERGE_DENIED` repete `echo "DROP TABLE x" | bq query`.
- Não verificado pelo QA: a suíte inteira (CI) e a busca de comandos que furem o hook, papel do adversário.

Resultado: aprovado com ressalvas
