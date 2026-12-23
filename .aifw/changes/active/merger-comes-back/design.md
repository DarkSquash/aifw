# Design — Merger volta sozinho ao PR

## Context

Linha do tempo da PRAC-38 (PR 66):

- 22:53 o Merger viu o conflito e encerrou com a issue ainda atribuída a ele. 22:54 e 00:27 o Craude resolveu e rodou `issue update PRAC-38 --assignee Merger`. A linha do tempo não tem `assignee_changed` nem execução do Merger depois disso: atribuir a quem já é o responsável não faz nada. Ficou parado até 02:40.
- Na PRAC-35 (PR 67) a issue estava com o usuário, o mesmo comando trocou o responsável e o Merger rodou. Foi indevido: o PR era do usuário.
- 02:46 o Merger recusou e atribuiu a issue ao usuário. A correção saiu às 02:50, mas a sessão usou `rerun-task`, e o Merger encerrou por a issue não ser dele. Nas PRAC-33, 34 e 39 a sessão atribuiu a issue de novo e funcionou. A skill não traz essa regra.

## Approach

1. Craude, ao terminar: lê o responsável da issue. Se for o Merger, tira a atribuição e atribui de novo, o que inicia a execução. Se for outro, não mexe: é recusa em correção, L3 CRITICAL ou dúvida de nível.
2. Sessão, depois de enviar a correção de uma recusa: issue em Em revisão e atribuída ao Merger, nunca `rerun-task`.
3. Merger: o passo 4 descreve a devolução nova; o resto fica igual.

## Decisions

- Só instruções, sem código nem wakeup novo. Ver ADR-0085.
- Sem ciclo: o Craude só devolve depois de um conflito novo, o Merger não faz push, e a sessão para na terceira recusa e pergunta à pessoa.

## Risks and rollback

- Se a segunda chamada do Craude falhar, a issue fica sem responsável: a instrução manda repetir e, se persistir, comentar na issue.
- Rollback: reverter o PR e regravar as instruções anteriores dos dois agentes com `multica agent update <id> --instructions`.
