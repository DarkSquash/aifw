# ADR-0051: Aprovação pelo relay do Remote Control

- Status: aceita
- Complementa: ADR-0048, ADR-0049

## Contexto

Em sessões do Remote Control no PC da pessoa, o relay do coordenador chega num envelope diferente do formato da nuvem: `<project_claude_message ...>` com um `<relay from="coordinator" ...>` dentro (às vezes só o `<relay>`, sem o invólucro). O hook só reconhecia `<coordinator-relay>`; o prompt caía no filtro de mensagem automática e os dois "sim" da pessoa de 29/11 foram ignorados. Além disso, a thread do Remote Control não tem a ferramenta de card de decisão, então a regra do ADR-0049 não se aplicava, e o servidor anexa ao relay qualquer mensagem da pessoa no chat principal, muitas vezes sobre outro assunto.

## Decisão

1. `relayed_message` aceita três aberturas: `<coordinator-relay>`, `<project_claude_message ...>` e `<relay from="coordinator" ...>` solto. Em todas, a parte anterior ao primeiro `<note>` (sem o `<session-context>`) precisa ter uma tag `<relay>` com `from="coordinator"`; sem ela, a mensagem é de outra thread ou de outro agente e não é relay. As demais regras do ADR-0048 seguem: `author="user"`, `id` começando com `cmsg_`, `at` depois do pedido, vale a mais recente, e o que vem depois do `<note>` é ignorado.
2. Uma mensagem repassada (relay, não wake) que não aprova (`specs.approving`) deixa o pedido pendente: o hook não chama `record_chat_approval`. O wake (digitado na thread) mantém o comportamento atual, em que qualquer outra resposta cancela. O chat digitado não muda.
3. `PROJECT_CARD_RULE` passa a ser condicional: com a ferramenta de card (`request_decision` ou `ask_decision`), o pedido sobe como card, como no ADR-0049; sem ela (thread do Remote Control), a pergunta é feita no chat da thread e o coordenador a leva ao chat principal. O "sim" conta digitado na thread ou repassado pelo coordenador com a mensagem da pessoa citada pelo servidor. O toque num card do próprio coordenador chega só como texto do coordenador e não aprova nada; o coordenador deve pedir que a pessoa digite "sim".

A citação se distingue da nota do coordenador porque o servidor a coloca antes do `<note>`. Isso não é à prova de falsificação: o hook só vê texto, o mesmo limite do envelope da nuvem, e é coerente com o hook proteger contra erro do agente, não contra adversário (ADR-0034).

## Consequências

- O "sim" da pessoa pelo Remote Control volta a aprovar o plano.
- Uma mensagem sobre outro assunto, anexada pelo servidor, não cancela mais um pedido pendente; só um wake ou o chat digitado cancela.
- O formato do envelope é do Claude Projects; se mudar, a mensagem não é reconhecida e a pessoa responde digitando "sim". Falha para o lado seguro.
- Um agente que escreva um `<relay from="coordinator">` com uma citação falsa antes do `<note>` não é barrado pelo hook, como já era com a nuvem.

## Rollback

Reverter a mudança.
