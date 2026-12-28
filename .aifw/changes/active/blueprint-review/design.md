# Design — Conteúdo do mapa do projeto conferido e mantido em dia

## Context

`intake.assess_blueprint` só vê seção vazia (ADR-0091). O ADR-0076 cortou a avaliação das respostas por um modelo porque ela só registrava, mandava o texto a um serviço externo e apontava falsos problemas. A atualização do mapa é uma linha em `mudancas.md`.

## Approach

1. **Conferência antes da aprovação.** `aifw intake status` traz, na avaliação `project-blueprint`, o `reviewDigest`: o digest do conteúdo do Charter (sem `state` e `approval`) com o texto do mapa. O `aifw-qa` confere o mapa contra o Charter, o repositório e ele mesmo, e só reprova com prova: contradição com arquivo e trecho, ou resposta que não decide nada e não está como `decidir antes de`. A sessão grava a resposta em `.aifw/intake-review.md`, com a linha `Digest: <reviewDigest>` e a linha `Resultado:`. `approve_workspace` recusa com `NOT_READY` sem o arquivo, com outro digest ou sem aprovação. Enquanto falta, o `nextAction` do `intake status` pede a conferência em vez da aprovação.
2. **Mapa em dia.** `review_result` passa a exigir, quando `docs/project-blueprint.md` existe, a linha `Mapa: atualizado`, `Mapa: sem efeito` ou `Mapa: desatualizado` no `independent-review.md`. Falta da linha e `desatualizado` falham o gate, que já é `hard`. A leitura ignora blocos de código e citações, como a de `Resultado:`. Quem escreve a linha é o `aifw-qa`, que compara o diff com o mapa e olha os pontos `decidir antes de` cujo momento chegou.

## Decisions

- Reaproveitar o `aifw-qa`, `review_verdict` e o gate `independent-review`: sem subagente, gate ou comando novo.
- O modelo aponta; quem aprova continua sendo a pessoa. O texto não vai a serviço externo.
- Descartado: lista de palavras vagas no código (falso positivo e fácil de contornar); trava no hook (há um corte do hook em andamento, e o gate basta); aviso por arquivo alterado, como dependência nova (ruído em cada atualização).

## Risks and rollback

- Reprovação injusta: a regra da prova limita; na discordância, a pessoa decide e o mapa registra a decisão.
- Mudança L2/L3 em andamento num projeto com mapa passa a precisar da linha `Mapa:`: vai na migração e no "Atenção ao atualizar".
- Rollback: reverter o commit do squash. `.aifw/intake-review.md` e a linha `Mapa:` ficam sem leitor e não quebram nada.
