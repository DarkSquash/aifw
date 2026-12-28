# ADR-0085: O Merger volta ao PR depois de conflito ou recusa

- Status: accepted; quem resolve o conflito primeiro e devolve a issue foi revisto pelo [ADR-0087](ADR-0087-session-resolves-conflict.md); o agente de conflitos saiu pelo [ADR-0098](ADR-0098-remove-conflict-agent.md); o número de recusas que para a sessão foi revisto pelo [ADR-0099](ADR-0099-attempt-limit-five.md)
- Date: 2026-12-23
- Impact: L2
- Change: `merger-comes-back`, PRAC-41
- Acrescenta a: [ADR-0069](ADR-0069-cascade-new-roles.md) e [ADR-0071](ADR-0071-project-work-rules.md)

## Contexto

Na PRAC-38 (PR 66) o Merger viu o conflito e encerrou com a issue ainda atribuída a ele. O Craude resolveu e rodou `issue update --assignee Merger`, mas atribuir a quem já é o responsável não gera evento nem nova execução. O PR ficou parado cerca de quatro horas.

Na PRAC-35 (PR 67) a issue estava com o usuário e o mesmo comando a passou ao Merger, que rodou sem dever: o PR era do usuário.

Depois de uma recusa, a sessão usou `rerun-task` na PRAC-38 e o Merger encerrou, porque a issue não era dele. Nas PRAC-33, 34 e 39 a sessão atribuiu a issue de novo e funcionou. A skill não trazia essa regra.

## Decisão

- Só instruções, sem código. O Craude lê o responsável da issue. Se for o Merger, tira a atribuição e atribui de novo, o que inicia a execução. Se for outro, não muda nada: a issue está com o usuário por recusa em correção, L3 CRITICAL ou dúvida de nível. Num impasse ou com testes falhando, atribui ao usuário. O texto fica em `docs/merger.md`, seção "Devolução pelo Craude", e é colado nas instruções do Craude.
- A sessão, depois de enviar a correção de uma recusa, comenta o que corrigiu, põe a issue em Em revisão e a atribui ao `mergerAgentId`, sem `rerun-task`. Se a issue ainda está com o Merger, tira a atribuição antes, senão ele não acorda. Não devolve L3 CRITICAL, `metadata.level: L3` nem PR com dúvida de nível. Na terceira recusa do mesmo PR, para e pergunta à pessoa; conta os reviews do PR cujo corpo começa com `Merger: recusado`, seja qual for o estado ou o autor, não pela memória (`references/multica.md`).
- O passo 4 do Merger diz que o Craude devolve a issue e que ele recomeça do passo 1.
- Não há ciclo: o Craude só devolve depois de um conflito novo, o Merger não faz push, e a sessão para na terceira recusa.

## Alternativa recusada

Um wakeup do Merger por CI terminada. Rodaria o Opus a cada CI, inclusive a primeira e as vermelhas, e acordaria o Merger em issues que são do usuário.

## Consequências

- As instruções vivas na Multica (Merger e Craude) são uma cópia: quando `docs/merger.md` muda, é preciso regravá-las com `multica agent update <id> --instructions`.
- Se a segunda chamada do Craude falhar, a issue fica sem responsável: o passo manda repetir e, se persistir, atribuir ao usuário e comentar na issue.
- O Merger e a sessão usam a mesma conta do GitHub, então o autor e o estado do review não distinguem uma recusa: todo review do Merger começa com `Merger: recusado`, `Merger: aprovado` ou `Merger: fica com o usuário` (passo 8 de `docs/merger.md`), e a sessão conta as recusas por esse prefixo.
- O Merger passa a rodar uma vez a mais por conflito resolvido e por recusa corrigida.

## Reversão

Reverter o commit e regravar as instruções anteriores dos dois agentes na Multica.
