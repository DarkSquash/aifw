# ADR-0049: Aprovação pelo card de decisão do projeto

- Status: aceita; a confirmação de instalar passou a ser opcional pelo [ADR-0090](ADR-0090-ask-only-what-matters.md); push na branch padrão e merge passaram a ser negados e a escrita fora da allowlist deixou de pedir, então não geram card, pelo [ADR-0108](ADR-0108-hook-allows-or-denies.md)
- Complementa: ADR-0037, ADR-0048
- Emenda: o [ADR-0102](ADR-0102-intake-chat-approval.md) levou a aprovação do Charter, do mapa e da adoção para o chat (item 5).

## Contexto

O ADR-0048 fez o hook aceitar o "sim" que chega pelo envelope de uma thread do Claude Projects. Faltava a regra do lado do agente: em uma thread, a pessoa acompanha o chat principal do projeto, e um pedido de aprovação feito só dentro da thread passa despercebido. Além disso, o toque num card de decisão chega à thread como `Chose "<opção>" on the decision card asking "<pergunta>"`, texto que o hook não lia como resposta.

## Decisão

1. Em uma thread do Claude Projects (a sessão tem a ferramenta de card de decisão do projeto, `request_decision` ou `ask_decision`), todo pedido de aprovação do AIFW sobe primeiro como card de decisão: o plano L2/L3 antes de `aifw spec request-approval` e cada confirmação que a skill exige (instalar, push, merge, allowlist, impasse). O card aparece no chat principal do projeto.
2. O card tem duas opções: a recomendada começa com "Sim, aprovar" e a outra com "Não, ajustar". Sem a ferramenta (chat local), nada muda.
3. O hook lê o toque no card pelo rótulo da opção, nunca pela pergunta, que pode ter "?" ou palavras de ressalva. O rótulo passa pelas mesmas regras de aprovação do ADR-0037/0044: "Sim, ..." aprova, qualquer outro cancela. Só vale na mensagem humana do envelope (`from="human" trust="principal" trigger="true"`) e depois do pedido de aprovação, como no ADR-0048.
4. Ao reconhecer o envelope do projeto, o hook lembra a regra ao agente.
5. Não altera a Constituição; as aprovações que só rodam no terminal da pessoa (`spec approve`, `intake approve` etc.) continuam assim.

## Consequências

- O pedido aparece primeiro no chat principal e uma resposta com um toque basta.
- O formato do texto do card é do Claude Projects; se mudar, a resposta não é reconhecida e a pessoa responde com "sim" digitado. Falha para o lado seguro.
- Um card de outra finalidade com opção "Sim..." respondido enquanto há um pedido pendente também aprova, como um "sim" digitado: a regra de pedido pendente e de horário é a mesma.
- Rollback: reverter a mudança.
