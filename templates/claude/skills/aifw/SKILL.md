---
name: aifw
description: Habilita o AIFW no projeto aberto. /aifw new para um projeto do zero; /aifw adopt para um projeto que já existe.
disable-model-invocation: true
argument-hint: "new | adopt"
---

# /aifw

Argumento: $ARGUMENTS

O AIFW é ativado por projeto, só quando o usuário pede. Trabalhe apenas na pasta do projeto aberto.

## Antes de tudo

1. `aifw --version` precisa funcionar. Se falhar, diga ao usuário para seguir a instalação no README do AIFW e pare.
2. Se a pasta não for um repositório git (`git rev-parse --is-inside-work-tree` falha), rode `git init` e avise o usuário. O AIFW usa o git para saber quais arquivos fazem parte do projeto; não faça commit nem configure remoto sem pedido.
3. Se a pasta ou uma pasta acima já tiver `aifw.yaml`, não reinicialize (o `aifw init` recusa projeto dentro de projeto): rode `aifw claude enable`, mostre `aifw intake status` e pare. O `enable` não é inofensivo: além de regravar hooks, skill e subagentes, por padrão, com o `graphify` no PATH, gera o grafo (`graphify update`, se ainda não existe) e instala os git hooks do graphify (que valem para todos os worktrees do repositório). Avise o usuário antes.
4. Numa única pergunta, confirme com o usuário:
   - id do projeto (proponha o nome da pasta em minúsculas, com hífens);
   - nome de exibição;
   - identidade para aprovações (`human:<nome>`).

## `new` — projeto do zero

1. `aifw init --id <id> --name "<nome>"`. Acrescente `--python` só se o usuário já tiver dito a stack; caso contrário ela sai do intake.
2. `aifw claude enable`.
3. Conduza a entrevista do intake com a skill `grilling`, usando as perguntas de `aifw intake status --json` como ponto de partida. Grave cada resposta com `aifw intake set --field <campo> --value <valor>`.
   - Na pergunta `documents`, recomende a lista pelo tipo de projeto (API: `openapi`; eventos: `asyncapi`; telas: `design-tokens` e `storybook`; serviço em produção: `runbook` e `observability`; várias partes: `c4`). Grave com `aifw intake set --field documents --value '[{id: openapi, path: contracts/openapi.yaml}]'`, ou `[]` para nenhum. Não crie os documentos agora.
4. Quando o intake estiver `ready`, mostre o Charter e peça aprovação. Aprovações só rodam no terminal da pessoa que aprova: o CLI recusa o shell do agente e pede que ela digite o id do projeto. Mostre o comando exato e peça para ela rodar `aifw intake approve --by human:<nome>`.

## `adopt` — projeto existente

1. Detecte a stack: `pyproject.toml` → `--python`; `pubspec.yaml`, `package.json` ou outra → sem flag, os gates saem do intake. Confirme na mesma pergunta do passo 4 acima.
2. `aifw init --id <id> --name "<nome>" --existing [stack]`.
3. `aifw claude enable`.
4. `aifw adopt analyze --write` e `aifw adopt apply`. Mostre o que foi descoberto: módulos, contratos, decisões e o que ainda é incerto. Aprovações só rodam no terminal da pessoa que aprova: o CLI recusa o shell do agente e pede que ela digite o id do projeto. Mostre o comando exato e peça para ela rodar `aifw adopt approve --by human:<nome>`.
5. Siga com o intake como no passo 3 de `new`; em `documents`, parta de `found`, os arquivos do projeto que já parecem ser cada documento, e use o caminho deles.

## Sem argumento ou argumento desconhecido

Explique as duas opções em duas linhas e pare.

## Ao terminar

Diga ao usuário para abrir uma nova sessão do Claude Code neste projeto. A partir dela valem o hook de permissões e impasses (`.claude/settings.json`) e a skill `aifw-workflow` do projeto.
