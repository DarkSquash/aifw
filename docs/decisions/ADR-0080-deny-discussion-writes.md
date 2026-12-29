# ADR-0080: Escrita externa proibida vale para PR e comentário

- Status: accepted; o merge de PR passou a ser negado com `remoteMutation: branches`, e a publicação segue `externalServices.writes`, negada com `denied`, pelo [ADR-0108](ADR-0108-hook-allows-or-denies.md)
- Date: 2026-12-22
- Impact: L2
- Change: `deny-discussion-writes`, PRAC-33

## Contexto

Com `externalServices.writes: denied` e `remoteMutation: branches`, o hook liberava `gh pr create`, `gh pr comment`, `gh issue comment` e os equivalentes por `gh api` e `curl`: a exceção de discussão de PR em `item_findings` vinha antes da checagem de `denied` em `decide_action`. O [ADR-0077](ADR-0077-audit-structure-commands.md) registrou isso como limite conhecido, mas o requisito REQ-AUTONOMY-WRITES-DENIED e `docs/security.md` dizem que toda escrita externa é negada.

## Decisão

A exceção de discussão não vale com `externalServices.writes: denied`. A escrita segue para `decide_action` e é negada com `policy-denies-external-write`; a leitura (`gh pr view`) cai no ramo de leitura externa e passa. Corrigido na exceção, não no classificador, porque `gh`, `gh api` e `curl` passam todos por ela.

## Consequências

- Projeto com `denied` e `branches` não abre mais PR pelo agente; quem quer isso usa `human-approval` ou `allowlist`.
- `allowlist` e `human-approval` não mudam: PR e comentário seguem `remoteMutation` ([ADR-0037](ADR-0037-agent-autonomy.md)).
- `git push` para branch de trabalho segue `remoteMutation`; merge de PR e publicação continuam pedindo confirmação.

## Reversão

Reverter o commit. Nenhum dado é migrado.
