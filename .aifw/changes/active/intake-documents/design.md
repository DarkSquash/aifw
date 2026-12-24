# Design — Documentos do projeto no intake e cortes de modelos e relatório do avaliador

## Context

`assess_charter` já trata `dataClassification` e `autonomy` como perguntas pela ausência da chave; `documents` segue o mesmo padrão. `validate_workspace` já calcula `context-integrity` só quando o gate está no `gates.yaml`; o gate novo segue esse caminho.

## Approach

1. `schemas/charter.schema.json`: propriedade opcional `documents` (array de objetos `{id, path}`, ids do enum, os dois obrigatórios, sem outras chaves).
2. `python/aifw/intake.py`: prompt e campo editável `documents`, conferido pela ausência da chave. `set_charter_field` recusa id repetido e caminho fora do projeto (`common.project_path`). `DOCUMENT_PATTERNS` (um regex por id) sobre `project_files(root)` dá `found`, acrescentado à pergunta em `assess_intake`; `assess_charter` continua sem ler o disco. `discovery.discover_project` não muda, porque entra no digest da adoção.
3. `python/aifw/gates.py`: builtin `project-documents`, só quando configurado, com `status` `pass` ou `warning` e a lista do que falta (ou "não respondido"). O caminho pode ser arquivo ou pasta. Vai com `enforcement: audit` em `templates/project-scaffold.json` e `profiles/python/gates.yaml`, níveis L1 a L3.
4. `python/aifw/assessment.py` e `cli.py`: saem `record_verdicts`, `report`, `render_report`, `suggestion`, `cell`, `SHAPES`, o que só eles usam e os dois comandos. O registro em `shadow.jsonl` fica igual.
5. `python/aifw/specs.py`: `update_status` monta os detalhes do `BLOCKED` com código, mensagem e ids.
6. Apagar os sete modelos. Textos: `/aifw`, `aifw-workflow` (`SKILL.md`, `mudancas.md`, `intake-impasse.md`), `HOW_TO_USE.md`, `docs/`, referência da CLI gerada, CHANGELOG e ADR-0088.

## Decisions

- Aviso e não bloqueio: no começo do projeto ainda não há API nem tela para documentar.
- `path` obrigatório: sem ele a validação não teria o que conferir.
- Projetos já criados não ganham o gate sozinhos; `docs/migrations.md` traz as linhas para colar.

## Risks and rollback

- Um projeto com intake completo volta a incompleto até responder à pergunta. É o efeito pedido, e não bloqueia trabalho.
- Quem usa `assess report` em script passa a receber erro de uso; os registros continuam em `.aifw/assessments/shadow.jsonl`.
- Um Charter com `documents` não é lido por um `aifw` antigo: atualize a instalação antes de responder.
- Rollback: reverter o commit do squash e apagar a chave `documents` dos Charters que a tiverem.
