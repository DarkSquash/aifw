# Proposal — Cortar aifw assess eval

## Intent

Card PRA-6 (Linear). Remover `aifw assess eval`, `python/aifw/assessment_eval.py` e `evals/assessment/`, que só serviram para calibrar o Decider durante o desenvolvimento (ADR-0033, ADR-0035). Só remoção, como no ADR-0047.

## Uso real (conferido em 2026-12-10)

- `assess eval`: rodado só em desenvolvimento, nas rodadas do juiz (outubro, `judge-opaque`) e numa rodada dos recursos `tasks/intake/traceability/decisions`. Nenhum hook, gate, skill, script de CI ou `verify_wheel.py` o chama.
- `assess report`: **fica**. O aviso de início de sessão (`assessment.py:919-922`) e a skill `aifw-workflow` mandam o agente rodá-lo quando há 50 avaliações sem veredito, e é o relatório que mostra os ids e os comandos de `assess verdict`. Cortá-lo deixaria `assess verdict` sem como saber o que julgar. O card pedia avaliar o corte; a decisão é manter.
- `assess verdict`: fica (card).

## Scope

1. Apagar `python/aifw/assessment_eval.py`, `tests_python/test_assessment_eval.py` e `evals/assessment/` (seis suítes).
2. `python/aifw/cli.py`: tirar o comando `assess eval` do parser e o ramo `if action == "assess eval"`.
3. Fixtures de CLI (`tests_python/fixtures/commands.json`, `cli-parity.json`) se citarem `assess eval`; `docs/cli-reference.generated.md` regenerado.
4. Texto: `docs/cli.md`, `HOW_TO_USE.md`, `docs/routing.md` (frase do `pathBelowExpected` e do `exactByStage` no eval), catálogo `resource:evals` (descrição), CHANGELOG, `PROJECT_MAP.md` se citar, ADR-0057.
5. Spec aceita: `REQ-ASSESSOR-SHADOW-METRICS` (task-assessor) deixa de citar o eval e o `pathBelowExpected`.

## Non-goals

- `assess report`, `assess verdict`, `change assess`, o modo sombra e os registros `.aifw/assessments/`.
- Constantes e funções de `assessment.py` que o eval usava: todas têm outro uso; nada mais sai de `assessment.py`.
- `route eval` e `evals/routing/`, `evals/reports/`.
- Histórico: ADRs antigos, `docs/plans/`, CHANGELOG antigo e `.aifw/changes/archive/`.

## Acceptance

- `aifw assess eval --help` falha com erro do argparse; `assess report`, `assess verdict` e `route eval` seguem iguais.
- Nenhuma referência viva a `assessment_eval`, `evals/assessment` ou `assess eval` fora do histórico.
- Suíte de testes, ruff e `aifw validate --change remove-assess-eval` verdes.
