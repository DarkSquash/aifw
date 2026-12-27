# Proposal — Remover o agente de conflitos (Craude)

## Intent

O agente de conflitos é só reserva desde o ADR-0087. Entre 13/12 e 23/12 ele resolveu 8 conflitos em 5 PRs (41, 47, 48, 66 e 67), quase todos só no CHANGELOG, e em outros 2 (PR 69) não fez push. Nenhum wakeup de conflito disparou nos PRs abertos de 24/12 a 27/12. A conversa do PR cobre o conflito pelo Auto-fix e pela espera em segundo plano, que também termina com conflito.

## Scope

- Skill (`references/multica.md`), texto do `aifw claude projects`, `docs/merger.md`, `docs/claude-code.md`, `aifw.yaml`, schema, spec `project-work-rules`, testes, ADR-0098 e CHANGELOG.
- Depois do merge, na Multica: arquivar o Craude (`agent archive`) e regravar as instruções vivas do Merger.
- Depois do merge, fora do repositório: tirar o wakeup do `~/.claude/CLAUDE.md` do usuário e atualizar a memória do projeto.

## Non-goals

- Apagar o agente, os wakeups já desabilitados ou o runtime linucao, que o Merger usa.
- Criar outro mecanismo para PR sem conversa aberta.
- Reescrever a decisão de ADRs antigos ou entradas já lançadas do CHANGELOG. (Ajustado na revisão: as entradas ainda não lançadas que ficaram falsas são corrigidas, como no PR 73, e a linha Status dos ADRs revistos aponta para o ADR-0098.)

## Acceptance

- Nenhum texto em vigor manda criar o wakeup de conflito nem cita o agente de conflitos como quem resolve.
- Um `aifw.yaml` com `spec.multica` sem `conflictAgentId` valida; com ele, também valida (ignorado); chave desconhecida continua recusada.
- O Merger, com PR em conflito, aguarda a conversa do PR com a issue ainda dele, e o comentário diz ao usuário para reabrir a conversa se ela foi encerrada.
- A devolução ao Merger pela conversa (tirar e pôr a atribuição) continua igual.
