# ADR-0052: Limpar o vocabulário antigo que restou depois do ADR-0050

- Status: accepted
- Date: 2026-11-29
- Impact: L3
- Change: `cleanup-stale-vocabulary`
- Relates: ADR-0046 (perfil de revisão), ADR-0047 (remoção de waiver, break-glass e eval), ADR-0048 (classificação em dois eixos e cinco papéis), ADR-0050 (primeira limpeza)

## Contexto

O ADR-0050 alinhou a Constituição, o README, o Charter e parte das specs aceitas, e deixou de fora, por escolha declarada, `REQ-SUBAGENTS-REVIEW-PROFILE` e `REQ-SUBAGENTS-REVIEW-FLOW`. A revisão dele e uma varredura acharam mais textos que descrevem o estado anterior:

- `docs/authority.md` admite uma "exceção temporária" registrada em ADR; o ADR-0047 tirou a exceção temporária.
- A regra `routing.eval-before-automation` de `policies/core.yaml` exige uma "conformance eval"; o `aifw eval` saiu, e a avaliação que existe é `aifw route eval` (evidência `routing-eval`).
- `docs/migrations.md` manda rodar "conformance evals".
- `REQ-SUBAGENTS-REVIEW-FLOW` põe duas etapas em toda revisão L2/L3; `REQ-SUBAGENTS-REVIEW-PROFILE` aplica o perfil leve a L2/L3 de risco baixo ou médio e usa os caminhos PLANNED/WORK; `REQ-ASSESSOR-SHADOW-METRICS` define `criticalDemoted` pelo caminho CRITICAL antigo. O código (`assessment.review_rule`, `path_context`, `report`) segue o ADR-0048.

## Decisão

1. `docs/authority.md`: "Não há exceção temporária (ADR-0047): mude a regra ou registre uma ADR."
2. `policies/core.yaml`: "conformance eval" vira "routing evaluation (`aifw route eval`)"; a versão da regra e a evidência `routing-eval` ficam, porque o mecanismo é o mesmo.
3. `docs/migrations.md`: "conformance evals" vira "avaliação de roteamento (`aifw route eval`)".
4. Specs aceitas, por deltas e `spec sync`: a revisão em duas etapas vale em L2 CRITICAL, L3 SAFE e L3 CRITICAL, e nos outros caminhos L2/L3 só o `aifw-qa` revisa; o perfil leve vale só em L3 SAFE; `criticalDemoted` conta veredito de complexidade L3 sobre sugestão de complexidade menor. Os nomes das chaves JSON ficam.
5. Nenhum código, teste, schema ou formato persistido muda. O status `waived` do schema de trace e as rotas FAST/WORK/BRAIN de `aifw route` ficam fora: o primeiro é formato persistido, o segundo é o roteamento vigente.

## Alternativas

- Deixar as specs como estão: `spec analyze` e os revisores seguem medindo o código contra um contrato que ele não cumpre.
- Remover a regra `routing.eval-before-automation`: a avaliação de roteamento existe e é a evidência da regra; só o nome estava errado.
- Tirar `waived` do schema agora: muda formato persistido sem necessidade provada; fica para decisão própria.

## Consequências

- Normas, docs e specs aceitas passam a descrever o hook e o avaliador como são.
- `aifw resolve build` regenera a effective policy e o lock com o novo texto.

## Rollback

Reverter o commit da mudança. Nada a migrar.
