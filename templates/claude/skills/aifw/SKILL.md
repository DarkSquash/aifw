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
3. Se a pasta ou uma pasta acima já tiver `aifw.yaml`, não reinicialize (o `aifw init` recusa projeto dentro de projeto): rode `aifw claude enable`, mostre `aifw intake status` e pare. O `enable` não é inofensivo: além de regravar hooks, skill e subagentes, por padrão, com o `graphify` no PATH, acrescenta ao `.graphifyignore` as exclusões dos arquivos do AIFW, gera o grafo (`graphify update`, se ainda não existe; com `--force` se já existe e essas linhas entraram agora) e instala os git hooks do graphify (que valem para todos os worktrees do repositório). Avise o usuário antes.
4. Numa única pergunta, confirme com o usuário:
   - id do projeto (proponha o nome da pasta em minúsculas, com hífens);
   - nome de exibição.

## `new` — projeto do zero

1. `aifw init --id <id> --name "<nome>"`. Acrescente `--python` só se o usuário já tiver dito a stack; caso contrário ela sai do intake.
2. `aifw claude enable`.
3. Leia `.claude/skills/aifw-workflow/references/intake-impasse.md` e conduza a entrevista como está lá, até a aprovação do Charter e do mapa, com um "sim" no chat. Antes da aprovação, não escreva código do produto.

## `adopt` — projeto existente

1. Detecte a stack: `pyproject.toml` → `--python`; `pubspec.yaml`, `package.json` ou outra → sem flag, o `init` configura o gate `tests` pela stack. Confirme na mesma pergunta do passo 4 acima.
2. `aifw init --id <id> --name "<nome>" --existing [stack]`.
3. `aifw claude enable`.
4. `aifw adopt analyze --write` e `aifw adopt apply`. Mostre o que foi descoberto: módulos, contratos, decisões e o que ainda é incerto. Não peça aprovação aqui: ela é uma só, no fim da entrevista.
5. Leia `.claude/skills/aifw-workflow/references/intake-impasse.md` e conduza a entrevista como está lá, partindo do código.

## Sem argumento ou argumento desconhecido

Explique as duas opções em duas linhas e pare.

## Ao terminar

Diga ao usuário para abrir uma nova sessão do Claude Code neste projeto. A nova sessão garante carregados o hook de permissões e impasses (`.claude/settings.json`), a skill `aifw-workflow` do projeto e os subagentes.
