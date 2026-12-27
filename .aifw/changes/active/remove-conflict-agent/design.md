# Design — Remover o agente de conflitos (Craude)

## Context

ADR-0069, ADR-0071, ADR-0085 e ADR-0087. O ADR-0087 recusou tirar o agente porque um PR sem conversa aberta ficaria parado; o ADR-0098 revê esse ponto com os números medidos.

## Approach

Só textos, schema e configuração; nenhum código Python muda. Os textos em vigor deixam de citar o agente e o wakeup. As duas seções do Craude saem de `docs/merger.md`. `conflictAgentId` sai do `required` e do `aifw.yaml`, e continua aceito no schema, descrito como ignorado.

## Decisions

- `conflictAgentId` fica opcional e ignorado, em vez de removido do schema: worktrees e branches antigas ainda trazem a chave e deixariam de validar.
- O agente é arquivado, não apagado: `multica agent restore` o traz de volta.
- A Multica só muda depois do merge, para as regras em vigor nunca apontarem para um agente arquivado.
- O PR desta mudança já não cria o wakeup de conflito.

## Risks and rollback

- PR em conflito com a conversa encerrada ou o PC desligado fica parado, sem perda de trabalho, até o usuário reabrir a conversa.
- Até a atualização automática do aifw instalado, `aifw validate` da instalação antiga recusa o `aifw.yaml` sem a chave; nesta branch, a validação roda com o código do repositório.
- Reversão: reverter o commit, `multica agent restore <id>` e regravar as instruções anteriores do Merger.
