# Design — Cortar audit e instructions

## Context

Ver proposal.md: uso real conferido no repositório, na skill, nos templates, no hook e no CI.

## Approach

1. `cli.py`: tirar o `command("audit")`, o bloco `if action == "audit"`, o laço que cria `instructions build/check` e o bloco `if action.startswith("instructions ")`.
2. `gates.py`: o laço dos gates embutidos passa a tratar só `context-integrity`; sai o import de `sync_instructions`. Um gate `instructions-integrity` configurado vira gate sem resultado, que bloqueia como qualquer gate obrigatório sem evidência (comportamento existente).
3. Apagar `python/aifw/instructions.py` e `templates/context/project-instructions.md` (se nada mais usar a pasta, ela some).
4. Testes: tirar os dois testes de instructions e o de falha de escrita em `test_context.py`; tirar `audit` e `instructions` de `tests_python/fixtures/commands.json` (e de `cli-parity.json`, se houver); `scripts/verify_wheel.py` sem as linhas de instructions.
5. Skill: `templates/claude/skills/aifw-workflow/SKILL.md` sem o parágrafo de `instructions build/check`; a cópia em `.claude/` regenerada por `aifw claude enable --no-graphify`.
6. Docs: README, HOW_TO_USE, `docs/existing-project-adoption.md`, `docs/flutter-mobile.md` e `docs/migrations.md` trocam `aifw audit` por `aifw map check` (e `adopt analyze --json` na adoção); `docs/context-intelligence.md` sem a seção de instruções e o gate; nota de migração nova e CHANGELOG.
7. Catálogo: sai `component:agent-instructions` de `.aifw/catalog.yaml`; `map build` e `resolve build` regeneram as projeções; `generate_cli_reference.py` regenera a referência.
8. ADR-0057 em `docs/decisions/` e a remoção de `REQ-CONTEXT-INSTRUCTIONS` pelo delta.

## Decisions

- Manter `doctor`: é o único check de ambiente; juntar em `validate` misturaria ambiente com gates de qualidade.
- Manter `claude projects`: usado na configuração deste Claude Project.
- Sem alias nem aviso de depreciação para `audit`: `map check` cobre.

## Risks and rollback

- Risco: projeto externo com o gate `instructions-integrity` passa a bloquear no `validate`. Mitigação: nota de migração; o caso deste repositório não liga o gate.
- Risco: script de alguém chama `aifw audit`. Mitigação: CHANGELOG aponta `map check`.
- Rollback: reverter o commit do PR; nenhum dado nem arquivo de controle de projeto é migrado.
