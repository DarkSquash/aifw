# ADR-0098: O agente de conflitos sai; só a conversa do PR resolve o conflito

- Status: accepted
- Date: 2026-12-27
- Impact: L2
- Change: PRAC-66
- Revê em parte: [ADR-0069](ADR-0069-cascade-new-roles.md), [ADR-0071](ADR-0071-project-work-rules.md), [ADR-0085](ADR-0085-merger-comes-back.md) e [ADR-0087](ADR-0087-session-resolves-conflict.md)

## Contexto

Desde o ADR-0087 o agente de conflitos (Craude) é só reserva. Entre 13 e 23/12 ele resolveu 8 conflitos em 5 PRs (41, 47, 48, 66 e 67), 7 deles só no CHANGELOG. Em 2 acionamentos no PR 69 não fez push, e quem resolveu foi a conversa. Nenhum wakeup de conflito disparou de 24 a 27/12.

A conversa do PR cobre o conflito pelo Auto-fix e pela espera em segundo plano, que termina com conflito. O Auto-fix sozinho não basta: o modo automático o bloqueou em 19 de 25 PRs.

## Decisão

Instruções, schema e configuração, sem código.

- Só a conversa que abriu o PR resolve o conflito. O wakeup de conflito deixa de ser criado.
- O Merger, com PR em conflito, aguarda a conversa com a issue ainda dele e diz à pessoa para reabri-la se foi encerrada.
- `conflictAgentId` deixa de ser obrigatório no schema e é ignorado.
- Depois do merge, o Craude é arquivado na Multica.

## Alternativas recusadas

- Manter o agente como reserva (revê a recusa do ADR-0087): o uso medido não paga o wakeup, a rechecagem e as instruções a manter.
- Apagar o agente em vez de arquivar: `multica agent restore` não o traria de volta.
- Remover a chave do schema: branches antigas, que ainda a trazem, deixariam de validar.

## Consequências

- Risco aceito: com a conversa encerrada ou o PC desligado, o PR em conflito fica parado até a pessoa reabrir a conversa.
- Limite: a regra "a conversa resolve", de 24/12, ainda não passou por um conflito real.
- As instruções vivas do Merger (cópia de `docs/merger.md`) precisam ser regravadas e o Craude arquivado depois do merge.

## Reversão

Reverter o commit, `multica agent restore <id>` e regravar as instruções anteriores.
