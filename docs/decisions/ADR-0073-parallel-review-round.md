# ADR-0073: Rodada 1 da revisão em paralelo e espera pelo envelope completo

- Status: accepted; a espera do `agy` (300 s, duas tentativas) foi revista pelo [ADR-0078](ADR-0078-review-delays.md); o `aifw-qa` depois da rodada 1 e a suíte dentro do `validate` foram revistos pelo [ADR-0106](ADR-0106-suite-only-in-ci.md)
- Date: 2026-12-18
- Impact: L2
- Change: sem pasta de change (L2 SAFE), PRAC-20, PR 54

## Contexto

PRAC-20. O ADR-0069 item 6 fixou a ordem security, adversary, tester, qa, em série. Security e adversary são independentes e cada um espera o Neon por minutos.

## Decisão

Revê o item 6 do [ADR-0069](ADR-0069-cascade-new-roles.md): na rodada 1, `aifw-security` e `aifw-adversary` rodam em paralelo, cada um devolvendo a própria seção (o orquestrador escreve o `independent-review.md`); depois vêm tester e qa. O contexto do avaliador (`review_extras`) e a skill dizem o mesmo. O laço de espera do `agy` termina quando o envelope JSON (`"status"`) está no arquivo, não no primeiro byte. O `aifw-qa` roda só `aifw validate --change`, que já roda o gate `tests`.

## Consequências

- No macOS não existe `timeout`; sem ele o comando `timeout 1200 agy` falha e o revisor trata como `Neon indisponível` (fallback Opus). O `gtimeout` do coreutils fica de fora porque o hook não o desembrulha e deixaria o `agy` sair do `--mode plan` sem ser visto.

## Reversão

Reverter o commit.
