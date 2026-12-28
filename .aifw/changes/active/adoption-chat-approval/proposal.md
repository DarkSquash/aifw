# Proposal — Adoção sem comandos manuais: um sim no chat e gate de testes configurado sozinho

## Intent

A pessoa aprova descoberta, Charter e mapa com um "sim" no chat, e o `init` configura o comando do gate `tests` pela stack. Pedido da pessoa em 2026-12-27, depois da simulação de adoção: hoje ela roda dois comandos no PowerShell e precisa pedir o comando de teste fora do Python.

## Scope

- `aifw intake request-approval`: um pedido só para o Charter, o mapa já conferido pelo `aifw-qa` (ADR-0101) e, em projeto existente, a descoberta. O hook grava a aprovação a partir da resposta da pessoa, com as mesmas regras do "sim" de um plano (ADR-0037, ADR-0074).
- `aifw init` preenche o comando do gate `tests` quando a raiz mostra a stack: Node, Flutter, Dart, Python, Go ou Rust.
- As skills `/aifw` e `aifw-workflow` usam o pedido novo e mandam o agente configurar o gate quando o `init` não souber.

## Non-goals

- Aprovar sem resposta da pessoa.
- Tirar `intake approve` e `adopt approve`: continuam no terminal, como reserva.
- `spec approve`, `impasse decide`, `impasse close` e `claude disable`: não mudam.
- Autonomia e classificação dos dados do Charter com efeito no hook: outra mudança.
- Mudar o `gates.yaml` de projeto já inicializado.

## Acceptance

1. Num projeto existente com descoberta aplicada, Charter pronto e mapa preenchido e conferido, `aifw intake request-approval` seguido de "sim" deixa `intake status` com `complete: true`, sem comando no terminal. Num projeto novo, o mesmo sem a descoberta.
2. Com algo faltando, inclusive a conferência atual do mapa, o pedido falha com `NOT_READY`, diz o que falta e não fica pendente.
3. Resposta que não é aprovação cancela o pedido. Mensagem automática, comando de barra e resposta em outra sessão não aprovam nem cancelam. Enquanto espera, a sessão fica congelada.
4. Se o Charter, o mapa ou a descoberta mudarem entre o pedido e o "sim", nada é aprovado e o agente é avisado.
5. `aifw init --existing` num projeto Node com script `test` grava o comando com o gerenciador do lockfile; em Flutter, Dart, Python, Go e Rust, o comando da stack. Sem teste declarado, com o `test` de exemplo do npm ou com mais de uma stack na raiz, o gate fica sem comando.
6. `intake approve` e `adopt approve` continuam negados ao agente.
