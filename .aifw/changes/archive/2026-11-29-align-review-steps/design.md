# Design — Alinhar textos da revisão ao ADR-0048

## Context

ADR-0048 definiu os revisores por caminho; ADR-0052 alinhou as specs aceitas, mas a skill, o `aifw-qa`, `docs/routing.md` e o README ficaram com "duas etapas" para toda L2/L3. O corpo do `aifw-qa` também presume que o adversário já rodou.

## Approach

1. SKILL.md:62 (template): "feita em duas etapas (ADR-0038) em L2 CRITICAL, L3 SAFE e L3 CRITICAL fora do perfil leve; nos demais caminhos e no perfil leve, só o `aifw-qa` revisa (ADR-0048, ADR-0046)". Os passos 1 e 2 ficam, com o passo 1 marcado como "quando o adversário roda".
2. `aifw-qa` (template): descrição como segunda etapa em L2 CRITICAL, L3 SAFE e L3 CRITICAL e revisor único nos demais caminhos L2/L3 e nos perfis interface e texto. No corpo, a abertura deixa de presumir o adversário, e uma regra diz que, como revisor único, ele faz também o eixo Spec; "Perfil leve" fica como está.
3. `docs/routing.md:31` e `README.md:40`: mesma correção; no README, a tabela da skill passa a ser descrita como L1–L3 × FAST/SAFE/CRITICAL (ADR-0048) em vez de FAST/WORK/BRAIN.
4. `aifw claude enable --no-graphify` regenera as cópias em `.claude/`; `aifw claude check` confere.
5. Delta de REQ-SUBAGENTS-REVIEW-FLOW com a regra do eixo Spec no revisor único e um `then` no cenário.
6. CHANGELOG.

## Decisions

- Revisor único faz o eixo Spec: sem isso, em L2 FAST/SAFE e L3 FAST ninguém confere o eixo Spec, o que contradiz "o `aifw-qa` revisa" no sentido do ADR-0048. É a mesma regra que o perfil leve já usa.

## Risks and rollback

- Risco: o texto do `aifw-qa` é regra para um agente; uma redação ambígua muda o que ele confere. Mitigação: revisão pelo `aifw-qa` com o diff.
- Rollback: `git revert` do commit e `aifw claude enable --no-graphify` para regenerar as cópias. Nenhum formato persistido muda.
