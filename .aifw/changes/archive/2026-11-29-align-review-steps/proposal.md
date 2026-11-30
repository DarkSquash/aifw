# Proposal — Alinhar textos da revisão ao ADR-0048

## Intent

Resíduo da revisão do ADR-0052: a skill `aifw-workflow` (linha 62), o template do `aifw-qa`, `docs/routing.md:31` e `README.md:40` ainda dizem que a revisão L2/L3 tem duas etapas. Pelo ADR-0048, o `aifw-adversary` roda só em L2 CRITICAL, L3 SAFE e L3 CRITICAL; em L2 FAST, L2 SAFE e L3 FAST o `aifw-qa` é o revisor único.

## Scope

- `templates/claude/skills/aifw-workflow/SKILL.md` e `templates/claude/agents/aifw-qa.md`, e as cópias instaladas em `.claude/` (regeneradas por `aifw claude enable --no-graphify`).
- `docs/routing.md`, `README.md`, `CHANGELOG.md`.
- Delta de REQ-SUBAGENTS-REVIEW-FLOW: quando o adversário não roda, o `aifw-qa` faz também o eixo Spec (hoje só o perfil leve diz isso; nos caminhos sem adversário o eixo Spec ficava sem dono).

## Non-goals

- Mudar a cascata, o hook, o gate `independent-review` ou código Python.
- Aposentar ou renomear o roteamento FAST/WORK/BRAIN (`route explain`, `change classify --complexity`, Constituição, evals): sistema vivo, mudança L3 à parte. Só a descrição da tabela da skill no README:40 entra aqui.

## Acceptance

- AC-1: nenhum texto de skill, subagente, `docs/` (fora de ADRs e changes arquivadas) ou README afirma duas etapas para toda revisão L2/L3; `grep -rn "duas etapas"` só acha textos que já restringem a L2 CRITICAL, L3 SAFE e L3 CRITICAL, ADRs e históricos.
- AC-2: a descrição e o corpo do `aifw-qa` dizem que ele é segunda etapa em L2 CRITICAL, L3 SAFE e L3 CRITICAL e revisor único (com o eixo Spec) nos demais caminhos L2/L3 e nos perfis interface e texto.
- AC-3: as cópias em `.claude/` batem com os templates (`aifw claude check` sem drift) e a suíte Python passa.
