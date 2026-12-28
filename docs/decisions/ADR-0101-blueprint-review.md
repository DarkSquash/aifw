# ADR-0101: Mapa do projeto conferido e mantido em dia

- Status: accepted
- Date: 2026-12-27
- Impact: L2
- Change: `blueprint-review`, PRAC-72
- Emenda: o [ADR-0102](ADR-0102-intake-chat-approval.md) exige a mesma conferência no `intake request-approval`.

## Contexto

O `aifw` só vê se as sete seções de docs/project-blueprint.md têm texto ([ADR-0091](ADR-0091-project-blueprint.md)), e manter o mapa em dia é uma regra das skills que nada impõe.

## Decisão

1. A avaliação `project-blueprint` do `intake status` traz o `reviewDigest` (conteúdo do Charter, sem `state` e `approval`, com o texto do mapa). O `aifw-qa` confere o mapa contra o Charter, o repositório e ele mesmo, e só reprova com prova: contradição com arquivo e trecho, ou resposta que não decide nada e não está como `decidir antes de`.
2. `intake approve` exige `.aifw/intake-review.md` com o `Digest:` atual e `Resultado:` aprovado ou aprovado com ressalvas; senão, `NOT_READY`.
3. Com o mapa no projeto, o gate `independent-review` exige a linha `Mapa: atualizado`, `sem efeito` ou `desatualizado`; a falta dela e `desatualizado` falham.
4. Sem subagente, gate ou comando novo. O modelo aponta; quem aprova continua sendo a pessoa.

Revê em parte o [ADR-0076](ADR-0076-audit-cuts-decisions.md) (nenhum modelo avalia as respostas) e o ADR-0091 (itens 2 e 3). Os motivos do ADR-0076 não valem aqui: aquela avaliação só registrava, mandava o texto a um serviço externo e apontava falsos problemas; o `aifw-qa` roda na conta Claude da pessoa, sem serviço externo novo, só reprova com prova e o resultado tem efeito.

## Alternativas descartadas

- Lista de palavras vagas no código: falso positivo e fácil de contornar.
- Trava no hook: há um corte do hook em andamento, e o gate basta.
- Aviso por arquivo alterado, como dependência nova: ruído em cada atualização.

## Consequências

- Projeto ainda não aprovado precisa da conferência; projetos já aprovados não mudam, e editar só o mapa depois não pede outra.
- Mudança L2/L3 em andamento num projeto com mapa passa a precisar da linha `Mapa:` (ver [migrations](../migrations.md)).
- Mudança sem pasta de spec (risco baixo ou médio) não tem revisão gravada: nela a regra do mapa continua só nas skills.
- Numa reprovação injusta, a pessoa decide e o mapa registra a decisão.

## Reversão

Reverter o commit do squash. `.aifw/intake-review.md` e a linha `Mapa:` ficam sem leitor e não quebram nada.
