# ADR-0111: A política de permissões vale como autorização permanente

- Status: accepted
- Date: 2026-12-29
- Impact: L3
- Change: `external-effects-rule`, PRAC-81
- Altera: Constitution §9, `safety.destructive-human-approval` (1.1.0) e [ADR-0108](ADR-0108-hook-allows-or-denies.md) (detecção de `DROP` e `TRUNCATE`)

## Motivação

O ADR-0108 fez o hook liberar escrita externa e publicação sem perguntar. A Constitution §9 ainda exigia a allowlist, e `safety.destructive-human-approval` exigia aprovação antes de ação irreversível. Divergência entre texto e regra é defeito L3 (Constitution §1). A pessoa decidiu em 29/12/2026 mudar as regras, não o comportamento.

## Decisão

A política de permissões do projeto (`.aifw/permissions.yaml`) vale como autorização permanente para a escrita externa e a publicação que libera. A política padrão não libera apagar dados em banco remoto, force push sem lease, apagar branch remota, mudar a branch padrão nem deploy de produção; só a pessoa muda isso. `remoteMutation: autonomous` é escolha da pessoa, e `--force-with-lease` em branch de trabalho roda. Com dados `confidential` ou `restricted`, o projeto só escreve em serviço externo da allowlist e não publica; push e deploy seguem as próprias chaves da política. O hook aplica estas regras aos comandos que reconhece; nos outros, elas continuam valendo para o agente.

Entram as correções dos defeitos achados pelo Merger no PR 103: `DROP`/`TRUNCATE` volta a ser visto em qualquer comando que não seja citação conhecida, e não só numa lista de programas de banco; segredo mostrado na tela; `git commit -F` com push; API do GitHub com host em variável; teste que grava arquivo durante impasse. O hook passa a reconhecer também `gh pr close -d` (`--delete-branch`), `vercel --target=production`, `vercel promote`, `vercel rollback`, `netlify deploy -p`, `bq rm`, `firebase firestore:delete` e `database:remove` e `gcloud spanner` ou `firestore ... delete`.

Este repositório grava `productionDeployment: denied` e tira a chave morta `opaqueCode`.

## Alternativas

- Manter as regras e negar publicação e escrita fora da allowlist: recusada pela pessoa.
- Deixar a divergência registrada só no ADR-0108: a Constitution §1 a trata como defeito.

## Riscos aceitos

- Uma publicação feita por engano não volta atrás.
- Escrita externa pode gerar custo ou repetição; o hook não limita, valem o plano aprovado e o log.
- O agente pode editar `.aifw/permissions.yaml` sem confirmação (ADR-0056), e a mudança vale na sessão antes do merge. Ela aparece no diff, o classificador a marca como L3 e o merge é da pessoa.
- SQL em arquivo, migração, script ou conector MCP continua sem ser visto.

## Reversão

Reverter o PR 103 restaura as regras anteriores e também as perguntas do hook, porque o ADR-0108 entra no mesmo PR. Não há dado a migrar.
