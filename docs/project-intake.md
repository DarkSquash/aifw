# Project Intake: o que o usuário decide no começo

O usuário entrega contexto de negócio, risco e autoridade. O agente descobre e recomenda tecnologia. As perguntas são adaptativas: campos já conhecidos não são perguntados novamente.

## Decisões humanas obrigatórias

O intake precisa entender, nesta ordem aproximada:

1. **Problema:** qual dor ou oportunidade o projeto resolve.
2. **Público:** quem usa, administra ou é afetado.
3. **Resultado e sucesso:** mudança observável, métricas ou critérios de aceitação.
4. **Escopo:** o que entra agora e o que fica explicitamente fora.
5. **Restrições:** prazo, orçamento, legislação, acessibilidade, compatibilidade, infraestrutura ou política interna.
6. **Dados e risco:** classificação, dados pessoais/sensíveis, retenção e consequências de erro.
7. **Autonomia:** ações locais permitidas, Git remoto, serviços externos, previews e produção.
8. **Preferências e proibições:** tecnologias obrigatórias ou vetadas, quando realmente existirem.
9. **Documentos:** quais o projeto precisa (ver abaixo).

Funcionalidades e ordem de entrega, arquitetura, padrões, integrações e publicação ficam no mapa do projeto (seção abaixo).

Stack não é uma decisão obrigatória do usuário. Se não houver preferência, `technicalPreference.mode` permanece `agent-recommend`.

## Documentos do projeto

O campo `documents` do Charter é uma lista de `{id, path}`, com `id` entre `c4`, `openapi`, `asyncapi`, `design-tokens`, `storybook`, `runbook` e `observability`, cada um uma só vez, e `path` (arquivo ou pasta) dentro do projeto. `[]` quer dizer nenhum. Enquanto a chave falta, `aifw intake status` pergunta por ela e mostra em `found` os arquivos que já parecem ser cada documento; a entrevista recomenda a lista pelo tipo de projeto.

```powershell
aifw intake set --field documents --value "[{id: openapi, path: contracts/openapi.yaml}]"
```

O intake não cria os documentos: cada um é escrito na mudança que cria ou altera a parte dele. O gate `project-documents` avisa, sem bloquear, o que ainda não existe ([Quality gates](quality-gates.md)). O conteúdo não é conferido.

## Mapa do projeto

docs/project-blueprint.md guarda o que foi decidido no começo, em projeto novo ou existente. O `PROJECT_MAP.md` é outra coisa: é gerado e mostra o que existe. O modelo tem sete seções: Produto; Funcionalidades e ordem de entrega; Dados; Tecnologia e arquitetura; Padrões; Integrações, ambientes e publicação; Riscos e dúvidas em aberto.

```powershell
aifw template copy --name project-blueprint.md --output docs/project-blueprint.md
```

Toda seção precisa de texto próprio: "Não se aplica" vale, seção vazia ou só com subtítulos não. O código só vê seção vazia; o conteúdo é conferido antes da aprovação (abaixo). A aprovação exige o mapa preenchido e conferido e vale para o Charter e o mapa. Depois, o mapa é um documento vivo: a mudança que altera uma decisão dele o atualiza, sem nova aprovação. Um ponto pode ficar para depois como `- <ponto>: decidir antes de <momento>`; o que impede começar vai em `unknowns` do Charter com `blocking: true`.

Em projeto novo, o agente não escreve código do produto antes da aprovação; em projeto existente, a falta do mapa é só aviso. São regras das skills: o hook não as impõe.

### Conferência antes da aprovação

Com o Charter pronto, não aprovado, e o mapa preenchido, a avaliação `project-blueprint` de `aifw intake status --json` traz o `reviewDigest`, o digest do conteúdo do Charter e do mapa, e o `nextAction` pede a conferência. O subagente `aifw-qa` confere o mapa contra o Charter, o repositório e ele mesmo, e só reprova com prova: contradição, ou resposta que não decide nada e não está como `decidir antes de`. Se a decisão é boa, quem julga é a pessoa. A sessão grava a resposta em `.aifw/intake-review.md`, e a aprovação (`aifw intake request-approval` ou `intake approve`) falha com `NOT_READY` se o arquivo faltar, não tiver a linha `Digest: <reviewDigest>` atual ou não trouxer `Resultado: aprovado` ou `aprovado com ressalvas` (qualquer `reprovado` recusa). Mudar o Charter ou o mapa antes da aprovação exige nova conferência; depois de aprovado, editar só o mapa não exige, e projetos já aprovados não mudam.

### Aprovação

O agente mostra a descoberta (em projeto existente), o Charter, o mapa e as ressalvas e roda `aifw intake request-approval`, que confere Charter `ready`, mapa preenchido e conferido e, em projeto existente, a descoberta aplicada; faltando algo, falha com `NOT_READY` e nada fica pendente. Um "sim" no chat aprova tudo de uma vez, com as regras do "sim" de um plano ([Claude Code](claude-code.md#aprovações)): a identidade é o `git config user.name`, qualquer outra resposta cancela e, se um arquivo mudar antes da resposta, nada é aprovado. `aifw adopt approve` e `aifw intake approve` continuam no terminal da pessoa, como reserva.

### Mapa em dia

Com o mapa no projeto, o gate `independent-review` exige no `independent-review.md` a linha `Mapa: atualizado` ou `Mapa: sem efeito`; sem ela, ou com `Mapa: desatualizado`, a mudança L2/L3 não passa ([Quality gates](quality-gates.md)). Limite: mudança sem pasta de spec (risco baixo ou médio) não tem revisão gravada, e nela a regra do mapa continua só nas skills.

## O agente descobre

Em projeto existente, antes de perguntar detalhes técnicos, o agente faz descoberta somente leitura:

- package manager, scripts, dependências e runtimes;
- estrutura de módulos e boundaries;
- CI, testes, lint, typecheck e build;
- contratos OpenAPI/AsyncAPI/GraphQL/Protobuf;
- ADRs, diagramas, design system e Storybook;
- autenticação, dados, observabilidade e deployment já existentes;
- inconsistências e unknowns, sem tratá-los como autorização para mudança.

Em projeto novo, ele pesquisa opções compatíveis com as decisões humanas e apresenta recomendação com trade-offs.

## Entrevista

A entrevista é conduzida pela skill `grilling` (ou `grill-me`, que a invoca). Ela cobre as perguntas de `aifw intake status` e as sete seções do mapa; em projeto existente, o agente lê o código antes, preenche o que já está decidido e pergunta o que falta ou se contradiz. O agente pergunta em rodadas, recomenda uma resposta para cada pergunta, descobre sozinho os fatos que estão no repositório e só leva ao usuário as decisões. Cada resposta é gravada com `aifw intake set --field <campo> --value <valor>`, que valida o schema (num campo de texto o valor é gravado cru, como digitado; num campo de lista ou objeto é lido como YAML, e um texto solto num campo de lista vira lista de um item); a skill não substitui o Charter nem a aprovação humana. Em um host sem essa skill, siga o mesmo método manualmente.

`intake status` só confere se cada campo está preenchido: "a definir" passa. O comando não avalia as respostas do Charter; julgar se uma é vaga cabe à entrevista e, no mapa, à conferência antes da aprovação (ADR-0101).

## Avaliações técnicas do agente

O intake também acompanha tarefas que pertencem ao agente, sem transformá-las em perguntas do Charter. `project-blueprint` vale para todo projeto: `pending` sem o arquivo, `invalid` com as seções ausentes ou vazias, `current` com todas preenchidas. Em `projectType: existing`, `brownfield-mapping` é obrigatório: discovery factual, aplicação como candidatos e confirmação humana entram no mesmo `intake status`. A revisão de princípios não faz parte do intake; ela acontece sobre o código, pela skill `code-review`, contra os padrões documentados do repositório.

`aifw intake status` separa dois conceitos:

- `ready`: as decisões do Charter estão prontas; a aprovação exige também o mapa do projeto preenchido e conferido;
- `complete`: o Charter está aprovado e inalterado desde a aprovação (`charterApproved`), e todas as avaliações técnicas obrigatórias do intake estão atuais. Editar um Charter aprovado exige aprová-lo de novo.

Cada item em `agentAssessments` declara responsável, estado (`pending`, `current`, `stale` ou `invalid`), artefato e próxima ação. Uma avaliação pendente não inventa uma nova decisão humana e mantém o intake incompleto. Só `project-blueprint` impede também a aprovação do Charter.

## Estados

O Charter começa `draft`. `aifw intake status` retorna perguntas faltantes, unknowns bloqueantes e avaliações técnicas do agente. Aprovação só é possível quando as decisões humanas estão prontas, o mapa está `current` e a conferência do conteúdo atual não reprovou; ela registra humano, instante e digest do conteúdo.

```text
draft → ready → conferência do mapa → human approval → approved ─┐
                                                                  ├→ intake complete
             agent assessments ───────────────────────────────────┘
```

Alteração material depois da aprovação cria Change Case, reaprovação proporcional e novo digest. A aprovação do Charter não aprova automaticamente produção, custos ou mudanças futuras.

## Anti-padrões

- perguntar “qual framework você quer?” antes de entender o produto;
- preencher requisitos ausentes por suposição silenciosa;
- repetir um questionário fixo mesmo quando o repositório já responde;
- misturar preferência pessoal com necessidade do projeto;
- deixar a decisão apenas numa conversa.
