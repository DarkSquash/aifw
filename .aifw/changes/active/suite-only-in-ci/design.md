# Design — Suíte inteira só no CI, testes pesados e QA em paralelo

## Context

O ruleset da `main` exige `verify` no Windows e no Linux, sem exceção, e o Merger recusa PR sem checks verdes. O CI testa o resultado do merge do PR com a `main`. O `spec archive` continua exigindo um `aifw validate` atual, que sem a suíte fica curto.

## Approach

Gate `tests` ausente do `.aifw/gates.yaml` significa "a suíte é do CI". Gate presente sem comando continua bloqueando. Assim não há opção nova. Em `python/aifw/hook_session.py`, um auxiliar lê o `.aifw/gates.yaml` e diz se o nível roda o gate `tests`; `record_validation` e `record` o usam no lugar da regra restrita a L0.

## Decisions

- Só este repositório perde o gate; scaffold e profiles ficam como estão.
- Nas rodadas 2 em diante, adversário e QA saem na mesma mensagem e devolvem as seções na resposta. Se o adversário reprovar, a seção do QA é descartada e ele volta depois da correção.
- O `aifw validate --change --write` final é da sessão principal, depois de o arquivo de revisão estar completo, porque editar o arquivo invalida o relatório.

## Risks and rollback

- Uma falha fora da área testada só aparece no CI, com o PR aberto; a conversa a corrige pelo Auto-fix.
- O repositório por módulo pode deixar um teste influenciar outro; mitigação: a decisão do hook não escreve nele, e o arquivo roda também em ordem com um processo só.
- QA perdido quando o adversário reprova: cerca de 5 min, em paralelo.

Rollback: reverter o commit devolve o gate e as regras; depois, `uv tool install --force .` e `aifw claude enable`.
