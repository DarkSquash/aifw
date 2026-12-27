# ADR-0087: A conversa do PR resolve o conflito; o agente de conflitos é reserva

- Status: accepted; o agente de conflitos saiu pelo [ADR-0098](ADR-0098-remove-conflict-agent.md)
- Date: 2026-12-24
- Impact: L2
- Change: PRAC-52
- Revê em parte: [ADR-0069](ADR-0069-cascade-new-roles.md), [ADR-0071](ADR-0071-project-work-rules.md) e [ADR-0085](ADR-0085-merger-comes-back.md)

## Contexto

Um conflito do PR com a branch padrão acorda ao mesmo tempo o agente de conflitos (wakeup da Multica) e o Auto-fix da conversa que abriu o PR. A regra mandava a conversa não resolver com `spec.multica`, mas o evento do Auto-fix manda resolver. Medido na PRAC-47: no PR 69 os dois resolveram o mesmo conflito e só a conversa fez push.

## Decisão

Só instruções, sem código.

- A conversa que abriu o PR resolve o conflito, com ou sem `spec.multica`: `git merge` da branch padrão (nunca rebase nem force push), preserva a intenção dos dois lados, roda os testes e faz push. Se não der para conciliar sem escolher um lado, pergunta à pessoa.
- Com `spec.multica`, depois do push ela comenta no PR um resumo por arquivo e devolve a issue ao Merger só se a issue estiver com ele (`--unassign` e depois `--to-id`). Com outra pessoa ou sem responsável, não muda a atribuição por causa do conflito.
- O agente de conflitos é a reserva, para quando não há conversa aberta. O wakeup de conflito continua igual. Acordado por ele, o agente agenda para si uma rechecagem em 30 minutos (wakeup `at`, que convive com o contínuo) e encerra; na rechecagem, só resolve se o PR seguir `CONFLICTING` (`docs/merger.md`).
- O Merger, com PR em conflito, aguarda a conversa (ou o agente de conflitos) com a issue ainda dele, e revisa a resolução de qualquer um dos dois.

## Alternativas recusadas

- Tirar o agente de conflitos: um PR sem conversa aberta ficaria parado.
- Comentário de reivindicação na issue: os dois acordam ao mesmo tempo e podem não ver o comentário um do outro, e uma reivindicação de conversa que parou precisaria de prazo do mesmo jeito.
- Esperar com `sleep` dentro da execução do agente: ocupa a execução e o runtime por 30 minutos.

## Consequências

- Sem conversa aberta, o conflito leva pelo menos 30 minutos a mais.
- Se a conversa passar de 30 minutos, os dois ainda podem resolver em paralelo; sem force push, o segundo push é recusado e não apaga o primeiro.
- O agente de conflitos roda mais uma vez por conflito.
- As instruções vivas na Multica (Merger e agente de conflitos) são cópias de `docs/merger.md` e precisam ser regravadas.

## Reversão

Reverter o commit e regravar as instruções anteriores dos dois agentes na Multica.
