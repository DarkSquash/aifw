# Intake, adoção e impasse

Lido no intake e na adoção, e antes de qualquer `aifw impasse` (`open`, `attempt`, `review`, `decide`, `revalidate`). A proibição de contornar aprovação humana e a abertura do caso na primeira correção que falhar estão no `SKILL.md`.

## Intake e adoção

- Resolva informações recuperáveis no repositório antes de perguntar. `ready` significa que as decisões do Charter estão prontas, e a aprovação exige também o mapa do projeto preenchido e conferido; `complete` inclui as avaliações técnicas atuais, não significa por si só que o Charter foi aprovado. Confira seu estado e registro.
- Para projeto existente sem baseline atual, `aifw adopt analyze --json` descobre fatos. Dentro da adoção autorizada, `adopt analyze --write` e `adopt apply` persistem candidatos para revisão.
- Não deduza responsabilidade, owner ou relação de runtime apenas por nomes de arquivos. Solicite julgamento humano somente sobre decisões que ainda não estejam resolvidas.
- O intake termina com duas coisas aprovadas juntas: o Charter e o mapa do projeto, `docs/project-blueprint.md`, que guarda o que foi decidido (o `PROJECT_MAP.md` é gerado e mostra o que existe).

## Entrevista

- Conduza a entrevista invocando a skill `grilling` pela ferramenta Skill. Ela cobre os campos que `aifw intake status --json` pergunta e as sete seções do mapa: Produto; Funcionalidades e ordem de entrega; Dados; Tecnologia e arquitetura; Padrões (código, testes, erros e visual); Integrações, ambientes e publicação; Riscos e dúvidas em aberto.
- Pergunte em rodadas, começando pelo que as outras respostas dependem (produto, funcionalidades e dados antes de tecnologia, padrões e publicação), com uma resposta recomendada por pergunta. O que o repositório responde, leia em vez de perguntar.
- Em projeto existente, leia o código antes, preencha o que já está decidido e pergunte só o que falta ou se contradiz ("há dois jeitos de tratar erro; qual vira o padrão?"). Contradição no código vira mudança própria, não conserto durante a entrevista.
- Ponto que a pessoa quer deixar para depois: aceite, registrando quando decidir, em "Riscos e dúvidas em aberto": `- <ponto>: decidir antes de <momento>`. O que impede começar vai em `unknowns` do Charter com `blocking: true`.
- Grave cada resposta do Charter com `aifw intake set --field <campo> --value <valor>`; editar um Charter aprovado o reabre. A skill não aprova nada.
- Na pergunta `documents`, recomende a lista pelo tipo de projeto (API: `openapi`; eventos: `asyncapi`; telas: `design-tokens` e `storybook`; serviço em produção: `runbook` e `observability`; várias partes: `c4`); em projeto existente, parta de `found`, os arquivos que já parecem ser cada documento, e use o caminho deles. Grave com `aifw intake set --field documents --value '[{id: openapi, path: contracts/openapi.yaml}]'`, ou `[]` para nenhum. Cada documento é escrito depois, na mudança que cria ou altera a parte dele.
- Ao fim, copie o modelo (`aifw template copy --name project-blueprint.md --output docs/project-blueprint.md`) e escreva o mapa curto: toda seção com resposta, "Não se aplica" quando for o caso.
- Antes de pedir a aprovação, confira o mapa: pegue o `reviewDigest` da avaliação `project-blueprint` em `aifw intake status --json`, leia `revisao.md` (sem essa leitura o hook nega a delegação), delegue a conferência do intake ao `aifw-qa` com ele no brief e grave a resposta inteira em `.aifw/intake-review.md`, substituindo o arquivo todo: acrescentada ao fim, um `Resultado:` antigo valeria para o digest novo. Reprovado: corrija o que o repositório responde, pergunte à pessoa o que é decisão e confira de novo (o digest mudou). Mudar o Charter ou o mapa antes da aprovação também pede nova conferência.
- Gate de testes: em projeto existente, se o gate `tests` de `.aifw/gates.yaml` ficou sem `command`, ache o comando de teste do projeto, rode uma vez, veja passar e grave no gate (lista de argumentos); sem testes, diga à pessoa. Em projeto novo, isso é feito na mudança que cria os primeiros testes.
- Conferência aprovada: mostre à pessoa a descoberta (em projeto existente), o Charter, o mapa e as ressalvas, e rode `aifw intake request-approval` como última ação do turno, sem outra pergunta. A sessão fica congelada até a resposta; só a resposta feita inteira de aprovação ("sim") aprova tudo de uma vez, qualquer outra cancela, e se um arquivo mudar no meio nada é aprovado: peça de novo.
- Se depois do "sim" o contexto não trouxer o aviso de aprovação registrada (hook ainda não carregado na sessão), mostre os comandos para a pessoa rodar no terminal dela: `aifw adopt approve --by human:<nome>` (projeto existente) e `aifw intake approve --by human:<nome>`. `<nome>` é o `git config user.name`, com hífen no lugar de espaço.

## Documentação existente e contexto

- `context check` verifica se as referências locais da documentação existem e ficam no projeto; não prova conteúdo correto.

## Impasse

- Registre cada tentativa: `aifw impasse attempt --id <slug> --hypothesis ... --intervention ... --evidence <arquivos> --outcome failure|success|inconclusive`. A evidência são arquivos do projeto que existem. A hipótese e a intervenção precisam ser realmente diferentes das anteriores; repetir abre o impasse na hora, salvo quando a repetição dá `success`, que resolve o caso. Caso `RESOLVED` não aceita tentativa: abra outro.
- Após 5 tentativas distintas sem sucesso (`failure` ou `inconclusive`), em qualquer nível, o caso fica `OPEN` e o hook congela as mudanças. Apresente ao usuário o resultado esperado, as tentativas, o que a evidência eliminou e a regra suspeita; então use `aifw impasse review`.
- `aifw impasse decide` registra a decisão humana e só roda com a confirmação do usuário. Depois da mudança aprovada, use `aifw impasse revalidate`. A pessoa também pode rejeitar a proposta (`aifw impasse decide --reject`, o caso volta a `OPEN`) ou encerrar o caso sem revalidação (`aifw impasse close --id <slug> --reason ... --by human:<nome>`); mostre o comando e peça para ela rodar.
- Alterações no framework precisam estar dentro da autorização real do usuário, não ser uma saída improvisada para seus bloqueios.
