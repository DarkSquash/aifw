# Design — Remover o headroom do aifw

## Context

- O app do Claude define `ANTHROPIC_BASE_URL=https://api.anthropic.com` no processo da sessão, o que vale sobre o `env` de `.claude/settings.local.json`. As chaves que o `enable` grava não têm efeito no app.
- O log do proxy (16 a 23/12/2026) tem zero requisições em `/v1/messages`: nem o app nem o `claude` do terminal passaram por ele. Há só 9 chamadas de teste a `/v1/compress`.
- 17 worktrees antigas do aifw ainda têm as duas chaves gravadas; a pasta principal e os outros projetos em `Projetos` não.

## Approach

1. Antes do merge, conferir que nenhuma worktree tem as chaves (evidence/keys.md: em 24/12 já estavam limpas, sem precisar do `--headroom off`).
2. Apagar de `python/aifw/claude.py` as constantes `HEADROOM_*`, `headroom_up`, `enable_headroom`, o parâmetro `headroom` de `enable_project`, a chave `headroom` do `disable_project`, o aviso do `check_project` e os imports que sobrarem; em `cli.py`, a opção `--headroom`.
3. Apagar `tests_python/test_headroom.py` e o fixture `no_real_headroom`; ajustar `test_structure_commands.py`: o `disable` não toca em `settings.local.json`.
4. Atualizar `docs/claude-code.md`, `HOW_TO_USE.md`, `docs/cli-reference.generated.md` (gerado), `templates/claude/skills/aifw/SKILL.md` e `CHANGELOG.md`; criar o ADR-0086 e marcar os ADR-0066 e ADR-0070 como substituídos.
5. Specs: `claude-headroom` perde todos os requisitos (o archive apaga o arquivo) e `REQ-HOOK-DISABLE` deixa de citar as chaves.

## Decisions

- Sem código de migração: as únicas sobras conhecidas são as 17 worktrees, já sem as chaves. O CHANGELOG diz quais chaves apagar à mão em outro lugar.
- `--headroom` passa a ser opção desconhecida e o comando falha com erro claro.
- Nada é desinstalado do PC: o programa headroom e o proxy ficam como estão.

## Risks and rollback

- Uma pasta não encontrada que ainda tenha as chaves só falha se o proxy for desligado e o `claude` for aberto nela pelo terminal; a correção é apagar as duas chaves de `.claude/settings.local.json`.
- Rollback: reverter o PR.
