# Intake, adoção e impasse

Lido no intake e na adoção, e antes de qualquer `aifw impasse` (`open`, `attempt`, `review`, `decide`, `revalidate`). A proibição de contornar aprovação humana e a abertura do caso na primeira correção que falhar estão no `SKILL.md`.

## Intake e adoção

- Resolva informações recuperáveis no repositório antes de perguntar. `ready` significa Charter pronto para aprovação; `complete` inclui as avaliações técnicas atuais, não significa por si só que o Charter foi aprovado. Confira seu estado e registro.
- Para projeto existente sem baseline atual, `aifw adopt analyze --json` descobre fatos. Dentro da adoção autorizada, `adopt analyze --write` e `adopt apply` persistem candidatos para revisão.
- Não deduza responsabilidade, owner ou relação de runtime apenas por nomes de arquivos. Solicite julgamento humano somente sobre decisões que ainda não estejam resolvidas.
- Conduza a entrevista do intake invocando a skill `grilling` pela ferramenta Skill, usando as perguntas de `aifw intake status --json` como fronteira inicial. Grave cada resposta com `aifw intake set --field <campo> --value <valor>`; editar um Charter aprovado o reabre. A skill não aprova nada.
- Na pergunta `documents`, recomende a lista pelo tipo de projeto (ids: `c4`, `openapi`, `asyncapi`, `design-tokens`, `storybook`, `runbook`, `observability`); em projeto existente, parta de `found`, os arquivos que já parecem ser cada documento. Grave com `aifw intake set --field documents --value '[{id: openapi, path: contracts/openapi.yaml}]'`, ou `[]` para nenhum. Cada documento é escrito depois, na mudança que cria ou altera a parte dele.

## Documentação existente e contexto

- `context check` verifica se as referências locais da documentação existem e ficam no projeto; não prova conteúdo correto.

## Impasse

- Registre cada tentativa: `aifw impasse attempt --id <slug> --hypothesis ... --intervention ... --evidence <arquivos> --outcome failure|success|inconclusive`. A hipótese e a intervenção precisam ser realmente diferentes das anteriores; repetir abre o impasse na hora, salvo quando a repetição dá `success`, que resolve o caso. Caso `RESOLVED` não aceita tentativa: abra outro.
- Após 5 tentativas distintas sem sucesso (`failure` ou `inconclusive`) em L0/L1, ou 2 em L2/L3, o caso fica `OPEN` e o hook congela as mudanças. Apresente ao usuário o resultado esperado, as tentativas, o que a evidência eliminou e a regra suspeita; então use `aifw impasse review`.
- `aifw impasse decide` registra a decisão humana e só roda com a confirmação do usuário. Depois da mudança aprovada, use `aifw impasse revalidate`. A pessoa também pode rejeitar a proposta (`aifw impasse decide --reject`, o caso volta a `OPEN`) ou encerrar o caso sem revalidação (`aifw impasse close --id <slug> --reason ... --by human:<nome>`); mostre o comando e peça para ela rodar.
- Alterações no framework precisam estar dentro da autorização real do usuário, não ser uma saída improvisada para seus bloqueios.
