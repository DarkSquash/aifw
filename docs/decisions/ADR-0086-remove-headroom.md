# ADR-0086: Remover o headroom do aifw

- Status: accepted
- Date: 2026-12-24
- Impact: L2
- Change: `remove-headroom`, PRAC-45
- Substitui: [ADR-0066](ADR-0066-headroom-proxy.md) e [ADR-0070](ADR-0070-headroom-default-on.md)
- Revê: [ADR-0077](ADR-0077-audit-structure-commands.md), item 12

## Contexto

O app do Claude define `ANTHROPIC_BASE_URL=https://api.anthropic.com` no processo da sessão e ignora o que o `aifw claude enable` gravava em `.claude/settings.local.json`. O log do proxy de 16 a 23/12/2026 não tem nenhuma requisição em `/v1/messages`, nem do app nem do terminal. Com as chaves gravadas e o proxy parado, o `claude` do terminal falharia.

## Decisão

Remover toda a integração com o headroom, sem código de migração.

## Consequências

- `--headroom` vira opção desconhecida e o comando falha.
- Quem ainda tiver `ANTHROPIC_BASE_URL=http://127.0.0.1:8787` e `ENABLE_TOOL_SEARCH=true` no `env` de `.claude/settings.local.json` apaga as duas chaves à mão.
- O programa headroom não é desinstalado.

## Reversão

Reverter o PR.
