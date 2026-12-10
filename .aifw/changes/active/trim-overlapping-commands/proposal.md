# Proposal — Cortar audit e instructions

## Intent

Card PRA-8: rever comandos sobrepostos ou sem uso e cortar o que não é usado.

## Uso real conferido

- `aifw validate`: núcleo do fluxo. A skill manda rodar em toda spec change e o archive exige a validação. Fica.
- `aifw doctor`: único que checa Python, Git, Windows e WSL, e mostra o estado do Claude Code. Documentado em `docs/windows-wsl.md`. Não se sobrepõe ao `validate`. Fica.
- `aifw audit`: junta o manifesto, a descoberta e o estado do `PROJECT_MAP`. O mesmo sai de `aifw map check` e `aifw adopt analyze --json`. Nenhum hook, skill, template, teste de fluxo ou CI chama. Sai.
- `aifw instructions build/check` e o gate `instructions-integrity`: nenhum projeto tem `.aifw/project-instructions.md` e nenhum `gates.yaml` liga o gate (só o exemplo em `docs/context-intelligence.md`). A skill cita, mas nunca foi usado. Sai.
- `aifw claude projects`: imprime o texto das instruções do Claude Project, que este projeto usa (ADR-0049). Fica.

## Scope

- Remover o comando `audit` da CLI e das docs.
- Remover `instructions build/check`, `python/aifw/instructions.py`, o template `templates/context/project-instructions.md`, o gate embutido `instructions-integrity`, a entidade `component:agent-instructions` do catálogo, o requisito `REQ-CONTEXT-INSTRUCTIONS`, o parágrafo da skill e os testes.
- ADR-0057, nota de migração e CHANGELOG.

## Non-goals

- Mudar `doctor`, `validate` ou `claude projects`.
- Remover `discovery.py`: `adopt analyze` usa.
- Apagar blocos `<!-- aifw:instructions -->` já gerados em projetos: são texto do usuário agora.

## Acceptance

- `aifw audit` e `aifw instructions` não existem em `aifw --help`; `doctor`, `validate` e `claude projects` seguem funcionando.
- Um `gates.yaml` antigo com `instructions-integrity` falha em `aifw validate` com gate desconhecido ou sem resultado, como descrito na nota de migração (sem passar em silêncio).
- `pytest`, `ruff check`, `ruff format --check`, `generate_cli_reference.py --check`, `map check` e `resolve check` passam.
- `grep` por `aifw audit`, `instructions build`, `instructions-integrity` fica vazio fora de ADRs, CHANGELOG, migrações e arquivo histórico.
