# RFC — Regras do core seguem a política de permissões do projeto

## Intent

O PR 103 (PRAC-81, ADR-0108) fez o hook liberar escrita externa e publicação, por decisão da pessoa. Duas regras do core dizem o contrário: a Constitution §9 ("ferramentas externas obedecem à allowlist") e `safety.destructive-human-approval` (aprovação antes de ação irreversível). Divergência entre texto e regra é defeito L3 (§1). A pessoa decidiu em 29/12/2026, 01h26 UTC, mudar as regras em vez do comportamento.

## Scope

1. **Constitution §9**, texto novo dos dois primeiros parágrafos (ajustado nas rodadas 1 e 2 da revisão, porque o primeiro prometia mais do que o hook faz):
   > Segredos nunca podem aparecer em prompts, logs, commits ou respostas. Dados e ferramentas externas obedecem à política de permissões do projeto e ao princípio do menor privilégio. Com dados `confidential` ou `restricted`, o projeto só escreve em serviço externo da allowlist e não publica; push e deploy seguem as próprias chaves da política.
   >
   > Git local e previews podem ser autônomos quando o Charter permitir. Push, PR, escrita externa, publicação, produção, destruição e irreversibilidade exigem a política de aprovação correspondente. A política de permissões do projeto vale como autorização permanente para a escrita externa e a publicação que ela libera. A política padrão não libera apagar dados em banco remoto, force push sem lease, apagar branch remota, mudar a branch padrão nem deploy de produção; só a pessoa muda isso. O hook aplica estas regras aos comandos que reconhece; nos outros, elas continuam valendo para o agente.
2. **`policies/core.yaml`**, `safety.destructive-human-approval`, versão 1.1.0:
   > Obtain explicit human approval before destructive, irreversible or production-impacting actions. The project permission policy is standing approval for the external writes and publication it allows. The default policy does not allow deleting data in a remote database, force-pushing without a lease, deleting remote branches, changing the default branch or deploying to production; only the human changes that. The hook enforces this on the commands it recognizes; on the others it still binds the agent.
3. **`.aifw/permissions.yaml`** deste repositório: `productionDeployment: denied`, os dois comentários desatualizados e a chave morta `opaqueCode`.
4. **Defeitos que o Merger provou no PR 103:** `DROP`/`TRUNCATE` em programa fora da lista (`bq`, `snowsql`, `curl` para outro endereço); `git commit -F .env` com push; segredo mostrado por `cp .env /dev/stdout`, `tee < .env`, `openssl -in .env` e `curl file://`; API do GitHub com host em variável; teste que grava arquivo durante impasse aberto.

## Alternatives

- Manter as regras e negar publicação e escrita fora da allowlist: recusada pela pessoa.
- Deixar a divergência registrada só no ADR-0108: a Constitution §1 a trata como defeito.

## Non-goals

- Nenhuma liberação nova no hook além do ADR-0108.
- `destructiveChanges`, `installs`, `commits` e os outros valores não mudam.

## Acceptance

- Constitution §9 e `core.yaml` dizem o mesmo e batem com as decisões do hook.
- Em nenhuma política (`destructiveChanges: denied`, `externalServices.writes: denied` ou `human-approval`, dados `confidential` ou `restricted`) um comando negado na `main` fica livre, salvo a citação de SQL e de segredo que o ADR-0108 libera.
- Os exemplos dos defeitos são negados; as citações e os usos comuns já testados continuam rodando.
- Projeto existente sem mudança no `permissions.yaml` continua válido.
