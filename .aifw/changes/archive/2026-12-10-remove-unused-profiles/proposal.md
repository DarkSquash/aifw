# Proposal — Remover os perfis flutter-mobile e web-ts

## Intent

Remove os perfis flutter-mobile e web-ts, sem uso em nenhum projeto, as flags --flutter e --web do init e as docs ligadas, com erro claro para manifest que ainda os cite.

Card PRA-9. Uso real conferido em 2026-12-10: o `aifw.yaml` deste repositório tem `profiles: []`, o `aifw-teste-bypass` usa `python`, e nenhum projeto em `Documents/Projetos` (Flutter, Python, Trabalho) tem `aifw.yaml`. A pessoa decidiu cortar os dois. Só remoção, como no ADR-0047.

## Scope

1. **Perfis:** apagar `profiles/flutter-mobile/` (inclusive `decisions/state-management.yaml` e as receitas `gates.*.yaml`) e `profiles/web-ts/`. `profiles/python/` fica.
2. **CLI:** `aifw init` perde `--flutter` e `--web`; fica `--python`. Sai o `require` de "só uma flag de stack", que perde sentido com uma flag. `workspace.gate_recipe` perde o ramo FVM do flutter-mobile.
3. **Compatibilidade:** `policy.resolve_workspace` falha com `AifwError` claro ("profile '<id>' não existe mais nesta versão; tire-o de spec.profiles do aifw.yaml") quando o manifest cita um perfil sem `profile.yaml`, em vez de `FileNotFoundError`.
4. **Docs e texto:** apagar `docs/flutter-mobile.md`; ajustar README, HOW_TO_USE, `docs/cli.md`, `docs/existing-project-adoption.md`, `docs/quality-gates.md`, a skill `/aifw` (`templates/claude/skills/aifw/SKILL.md`), o caso `adopt-flutter` de `evals/assessment/context-cases.yaml`, CHANGELOG (Unreleased) e `docs/migrations.md` (nota). ADR-0004 vira "substituído pelo ADR-0060" e ADR-0006 ganha nota de emenda; os arquivos ficam como histórico.
5. **Derivados:** `.aifw/catalog.yaml` sem `profile:flutter-mobile` e `profile:web`; `PROJECT_MAP.md` por `aifw map build`; `docs/cli-reference.generated.md` pelo script; `docs/architecture/discovered.md` e `.aifw/adoption/discovery.json` sem os caminhos apagados.
6. **Testes:** tirar os casos web-ts e flutter-mobile de `test_audit_features`, `test_workflows`, `test_open_items` (trocar por `python`); `test_cli` passa a checar que `--web` falha sem criar `aifw.yaml`; teste novo do erro de perfil removido.
7. **ADR-0060** registrando o corte.

## Non-goals

- Detecção de stack em `discovery.py` (pubspec, flutter) e regras de comando de `shell.py` (`flutter pub`, `flutter test`): são genéricas e ficam.
- `catalogs.py` (laço de catálogos de decisão por perfil): fica; corte de catálogos é o PRA-7.
- Perfil `python`, `CONSTITUTION.md`, `.aifw/changes/archive/`, CHANGELOG antigo, `docs/audits/`, `docs/plans/`.
- Migração automática que edite o `aifw.yaml` de outros projetos.

## Acceptance

- `profiles/` só tem `python/`; `docs/flutter-mobile.md` não existe.
- `aifw init --flutter` e `aifw init --web` falham no argparse sem criar `aifw.yaml`; `aifw init --python` continua aplicando a receita.
- Manifest com `profiles: [web-ts]` faz `resolve_workspace` falhar com `AifwError` que nomeia o perfil.
- `grep -rn "flutter-mobile\|web-ts\|--flutter\|--web"` fora de histórico (ADRs antigos, archive, CHANGELOG antigo, audits, plans, ADR-0060, migrations) não acha nada.
- pytest inteiro, ruff, `aifw map check`, verificação da referência da CLI e `aifw validate --change remove-unused-profiles` passam.
