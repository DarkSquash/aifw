# ADR-0102: Aprovação do intake pelo chat

- Status: accepted
- Date: 2026-12-28
- Impact: L2
- Change: `adoption-chat-approval`, PRAC-73

## Contexto

O "sim" no chat valia para planos; Charter e adoção só eram aprovados no terminal da pessoa ([ADR-0049](ADR-0049-approval-by-project-card.md), item 5). Na adoção simulada, ela rodava dois comandos no PowerShell e ainda precisava pedir o comando de teste fora do Python.

## Decisão

1. `aifw intake request-approval` confere o Charter `ready`, o mapa preenchido e conferido pelo `aifw-qa` ([ADR-0101](ADR-0101-blueprint-review.md)) e, em projeto existente, a descoberta aplicada; faltando algo, falha com `NOT_READY` e nada fica pendente.
2. O hook `UserPromptSubmit` grava a aprovação com as regras do "sim" de um plano ([ADR-0037](ADR-0037-agent-autonomy.md), [ADR-0074](ADR-0074-audit-hook-reliability.md)): só a resposta inteira de aprovação aprova, qualquer outra cancela, a sessão fica congelada até ela e, se um dos arquivos aprovados mudar no meio, nada é aprovado. A identidade é o `git config user.name`.
3. `adopt approve` e `intake approve` continuam, só no terminal da pessoa, como reserva.
4. O `init` sem profile preenche o comando do gate `tests` quando a raiz mostra uma única stack com testes declarados.

Altera o item 5 do ADR-0049 e o ADR-0037 e completa o [ADR-0091](ADR-0091-project-blueprint.md) e o ADR-0101. `spec approve`, `impasse decide`, `impasse close` e `claude disable` não mudam.

## Alternativas descartadas

- Um pedido por parte: três respostas onde uma basta.
- Aprovar sem a pessoa: a aprovação é o limite humano do intake.
- Tirar os comandos do terminal: a sessão do `/aifw` pode não ter carregado o hook.

## Consequências

- Um "sim" dado a outra pergunta poderia aprovar; o congelamento e o cancelamento por qualquer outra resposta são os mesmos dos planos.
- A conferência do mapa vale nos dois caminhos.
- Projeto já inicializado não ganha o comando do gate sozinho (ver [migrations](../migrations.md)).

## Reversão

Reverter o commit do squash. Os registros gravados têm o formato de hoje e continuam válidos.
