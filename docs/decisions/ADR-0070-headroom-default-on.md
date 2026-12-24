# ADR-0070: Headroom ligado por padrão no `aifw claude enable`

- Status: superseded by [ADR-0086](ADR-0086-remove-headroom.md)
- Date: 2026-12-18
- Impact: L1
- Change: `headroom-default-on`

## Contexto

Issue PRAC-17, pedido do usuário. O ADR-0066 deixou o headroom opt-in: sem a opção, o `enable` não tocava nele. O pedido é que o padrão seja ligado.

## Decisão

Revê o item 1 do [ADR-0066](ADR-0066-headroom-proxy.md): sem a opção, `aifw claude enable` vale `--headroom on`, com as mesmas salvaguardas (só grava com `headroom` no PATH e `/health` 200; senão a chave `headroom` diz o motivo e nada é gravado).

## Consequências

- O `enable` faz uma requisição a `127.0.0.1:8787/health` toda vez.
- `--headroom off` não fica guardado: o próximo `enable` sem opção liga de novo se o proxy estiver no ar. Passe `--headroom off` toda vez para manter desligado.

## Reversão

Reverter o commit.
