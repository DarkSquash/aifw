# Proposal — Documentos do projeto no intake e cortes de modelos e relatório do avaliador

## Intent

O intake define quais documentos o projeto precisa e a validação avisa o que falta; saem sete modelos sem uso, assess report e assess verdict, e as checagens repetidas do fechamento de mudança.

Hoje o intake não pergunta por documento nenhum. A Constituição cita C4, contratos de API, runbook e observabilidade, mas nada cobra; design tokens e Storybook não são citados. Decisão do dono em 2026-12-24, sobre a avaliação da PRAC-49.

## Scope

1. Campo `documents` no Charter: lista de `{id, path}`, com `id` entre `c4`, `openapi`, `asyncapi`, `design-tokens`, `storybook`, `runbook` e `observability`. Lista vazia quer dizer "nenhum".
2. `intake status` pergunta por `documents` enquanto a chave falta e mostra, em `found`, os arquivos do projeto que parecem ser cada documento.
3. Gate `project-documents` (`audit`) nos projetos novos e no profile python: avisa, sem bloquear, quais documentos da lista ainda não existem.
4. Skills e docs: a entrevista recomenda a lista, e cada documento é escrito na mudança que cria ou altera a parte dele.
5. Saem os modelos `spec.md`, `technical-plan.md`, `constitution.md`, `capability-spec.yaml`, `project-charter.yaml`, `impasse.yaml` e `policy-set.yaml`.
6. Saem `aifw assess report` e `aifw assess verdict`. O avaliador e `change assess` ficam.
7. `spec status --set ready` mostra código, mensagem e ids de cada bloqueio, e o fechamento de mudança deixa de pedir `spec validate`, `spec analyze` e `spec sync`. Os três comandos ficam.

## Non-goals

- Leitor de Makefile do hook e a entrada `assess verdict` em `shell.py`: mudança separada (núcleo do hook, L3).
- Refazer a adoção e reaprovar o Charter deste repositório, e ligar o gate novo aqui: o `aifw` instalado recusaria o campo novo até ser atualizado.
- Criar os documentos ou conferir o conteúdo deles.

## Acceptance

- Charter sem `documents` deixa o intake não pronto, com a pergunta; `[]` e uma lista válida respondem. Id desconhecido ou repetido, item sem `path` e caminho fora do projeto são recusados.
- Um Charter aprovado antes desta mudança continua com `charterApproved: true`; o intake passa a pedir só a resposta nova.
- Num projeto existente com `docs/openapi.yaml` e `.storybook/main.ts`, a pergunta traz os dois em `found`.
- Com `openapi` na lista e o arquivo ausente, o gate sai em `warnings`, sem blocker; com o arquivo, passa. Projeto sem o gate no `gates.yaml` não muda.
- `template list` traz os 7 modelos da lista mais `adr.md`, `capability-delta.yaml`, `change-tasks.yaml`, `threat-model.md` e `traceability.yaml`.
- `aifw assess report` falha com erro de uso; o pedido continua recebendo o caminho do avaliador.
- `spec status --set ready` com bloqueio sai com 2 e mostra a mensagem de cada achado.
- Suíte, lint, formato, `generate_cli_reference.py --check` e build passam.
