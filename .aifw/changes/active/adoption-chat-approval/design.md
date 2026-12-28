# Design — Adoção sem comandos manuais: um sim no chat e gate de testes configurado sozinho

## Context

O hook `UserPromptSubmit` já grava a aprovação de um plano a partir da resposta da pessoa (`specs.record_chat_approval`). Charter e adoção ficaram de fora (ADR-0049, item 5). O Claude Code recarrega `hooks` na sessão em curso, inclusive quando a pasta `.claude/` nasce nela (code.claude.com/docs/en/settings, "When edits take effect"), então o "sim" pode valer na própria sessão do `/aifw`.

O scaffold sem profile traz o gate `tests` sem comando, e nenhuma skill manda configurá-lo.

## Approach

1. **Pedido.** `aifw intake request-approval` confere as partes (Charter `ready`, mapa `current`, conferência do mapa sem pendência por `review_gap`, descoberta `review-required` ou já aprovada em projeto existente) e grava `.aifw/approval-request.yaml` com o instante e o digest delas. O hook anota a sessão dona em `.aifw/runs/approvals/`, como já faz com mudanças; o nome não pode colidir com o id de uma mudança.
2. **Resposta.** O caminho de `user_prompt` é o mesmo: `approving`, envelope do Claude Projects, mensagem atrasada, automática e de barra. Com aprovação, o hook confere o digest, chama `approve_mapping` (se pendente) e `approve_workspace`, com a identidade do `git config user.name`. As condições são todas conferidas antes da primeira escrita. Dois pedidos pendentes na sessão, de qualquer tipo: nenhum é aprovado.
3. **Congelamento.** `awaiting_reply` passa a ver também esse pedido.
4. **Gate.** `initialize_project` põe no gate `tests` do scaffold o comando da stack e passa tudo por `adapt_gates`, que já troca o gerenciador e tira o comando de ferramenta não declarada. Mais de uma stack na raiz: sem comando.
5. **Skills.** Fim da entrevista: mostrar descoberta, Charter e mapa, rodar o pedido e parar. Sem o aviso do hook de que a aprovação foi registrada, cair nos comandos do terminal. Em projeto existente sem comando de teste, o agente acha o comando, roda uma vez e grava em `.aifw/gates.yaml`; em projeto novo, na mudança que cria os primeiros testes.

## Decisions

- Um pedido para as três partes, em vez de um por parte: a pessoa responde uma vez.
- O digest existe porque outra sessão pode editar os arquivos durante a espera. É o sha256 dos arquivos aprovados: Charter, mapa, conferência do mapa, catálogo e adoção.
- A aprovação passa por `approve_workspace`, a mesma função do terminal: a conferência do mapa vale nos dois caminhos.
- ADR-0102 (0099 a 0101 reservados por outras conversas), que altera o item 5 do ADR-0049.
- Impacto L2, como a mudança anterior nas regras de aprovação do hook (`hook-less-strict`).

## Risks and rollback

- Aprovar por engano: um "sim" a outra pergunta. O congelamento e o cancelamento por qualquer outra resposta já tratam isso nos planos.
- A sessão do `/aifw` pode não ter carregado o hook: a reserva é o terminal.
- Outras conversas mexem nas skills (PRAC-69) e no hook (PRAC-67): conflito resolvido com merge da `main`.
- Rollback: reverter o PR. Os registros gravados têm o formato de hoje e continuam válidos.
