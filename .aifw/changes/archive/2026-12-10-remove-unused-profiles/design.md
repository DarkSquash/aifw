# Design — Remover os perfis flutter-mobile e web-ts

## Context

Os perfis `flutter-mobile` (ADR-0004) e `web-ts` (v0.1) e as flags `--flutter`/`--web` (ADR-0006) não estão em uso em nenhum projeto da pessoa (conferido em 2026-12-10). Ver proposal.md.

## Approach

Só remoção, no padrão do ADR-0047.

1. `git rm -r profiles/flutter-mobile profiles/web-ts docs/flutter-mobile.md`.
2. `python/aifw/cli.py`: `--flutter` e `--web` saem do laço de flags do `init`; o bloco do `init` vira `profiles=["python"] if args.python else []`, sem o `require` de flag única.
3. `python/aifw/workspace.py` `gate_recipe`: some o `if profile == "flutter-mobile"` (e o import de `Path` se ficar sem uso).
4. `python/aifw/policy.py` `resolve_workspace`: antes de ler cada `profile.yaml`, `require(file.is_file(), f"Profile '{p}' não existe mais nesta versão; tire-o de spec.profiles do aifw.yaml.", "POLICY_CONFLICT")` (ou o código de erro que o módulo já usa para entrada inválida).
5. Testes conforme proposal §6.
6. Texto conforme proposal §4 e §5; regenerar derivados com `python scripts/generate_cli_reference.py` e `aifw map build`.
7. ADR-0060 (`docs/decisions/ADR-0060-remove-unused-profiles.md`): contexto, decisão, alternativas (manter flutter-mobile por causa dos apps Flutter sem AIFW; aviso de deprecated), consequências, rollback.

## Decisions

- Erro claro em vez de ignorar perfil desconhecido: ignorar mudaria a política efetiva calada.
- ADR-0004 e ADR-0006 ficam como arquivos (histórico), com status atualizado.

## Risks and rollback

- Projeto que cite `flutter-mobile` ou `web-ts` em `spec.profiles` passa a falhar em `aifw resolve` até tirar o perfil (o `validate` não lê os perfis e não falha). Nenhum projeto conhecido faz isso; a nota de migração descreve o passo.
- Rollback: reverter o commit. Nenhum formato persistido muda; um `aifw.yaml` antigo volta a resolver com o código antigo.
