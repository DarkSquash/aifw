# Proposal — Revisores externos: espera do agy de 20 min

## Intent

O limite do agy no aifw-security e no aifw-adversary passa de 600 para 1200 s, e o laço de espera repete até 8 vezes. Em 26/12 duas revisões com diff de 87 KB foram cortadas aos 10 min com a resposta ainda sendo gerada.

## Scope

Os dois templates, o requisito REQ-ROLES-NEON-PACKAGE, o teste, o ADR-0097, `docs/claude-code.md` e o CHANGELOG.

## Non-goals

Mudar a regra de nova tentativa, o fallback para o Opus, o limite dos gates ou o laço do aifw-qa.

## Acceptance

- Os dois templates rodam o `agy` com `timeout 1200`.
- As repetições do laço de espera somam pelo menos o limite do `agy`, conferido por teste.
- Tempo esgotado continua indo direto para "Neon indisponível", sem nova tentativa.
- Nenhum texto em vigor afirma o limite antigo de 600 s para o `agy`; ADRs e entradas antigas do CHANGELOG ficam como histórico.
