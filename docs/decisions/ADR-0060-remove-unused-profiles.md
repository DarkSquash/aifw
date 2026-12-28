# ADR-0060: Remover os perfis flutter-mobile e web-ts

- Status: accepted
- Date: 2026-12-10
- Impact: L2
- Change: `remove-unused-profiles`
- Amends: ADR-0004 (perfil `flutter-mobile` e receitas de gates) e ADR-0006 (flags `--flutter` e `--web` do `init`)
- Emenda: o [ADR-0102](ADR-0102-intake-chat-approval.md) faz o `init` sem profile preencher o gate `tests` pela stack da raiz; "os gates saem do intake" não vale mais para esse gate.

## Contexto

Card PRA-9. Os perfis `flutter-mobile` e `web-ts` e as flags `--flutter` e `--web` do `aifw init` não estão em uso. Conferido em 2026-12-10: o `aifw.yaml` deste repositório tem `profiles: []`, o único outro projeto com AIFW usa `python`, e nenhum projeto Flutter da pessoa tem `aifw.yaml`. Sem uso real, os perfis só aumentam a superfície de regras, receitas de gates, testes e documentação.

## Decisão

1. Apagar `profiles/flutter-mobile/`, `profiles/web-ts/` e o guia `flutter-mobile.md`.
2. `aifw init` perde `--flutter` e `--web`; fica `--python`. O argparse recusa as flags removidas.
3. `gate_recipe` perde o ramo de FVM do Flutter.
4. `resolve_workspace` falha com `POLICY_CONFLICT` e mensagem que cita o id quando `spec.profiles` aponta para um perfil que não existe, antes de gravar `effective-policy.json`.
5. ADR-0004 e ADR-0006 ficam como histórico, com estado e emenda atualizados. O catálogo perde `profile:flutter-mobile` e `profile:web`.

## Alternativas descartadas

- Manter `flutter-mobile` para os apps Flutter sem AIFW: a pessoa decidiu cortar; dá para recriar depois a partir do histórico git.
- Aviso "deprecated" no `init` e no `resolve`: mantém o código e os testes que a mudança quer remover.
- Ignorar calado um perfil desconhecido: mudaria a política efetiva sem avisar.

## Consequências

- Um manifest que cite `flutter-mobile` ou `web-ts` em `spec.profiles` falha em `aifw resolve` com erro claro (`aifw validate` não lê os perfis) até a pessoa tirar o perfil e configurar os gates em `.aifw/gates.yaml`. Nenhum projeto conhecido faz isso.
- Projetos Web e Flutter novos entram sem flag de stack; os gates saem do intake.

## Rollback

Reverter o commit da mudança e regenerar os derivados com `scripts/generate_cli_reference.py` e `aifw map build`. Nenhum formato persistido muda.
