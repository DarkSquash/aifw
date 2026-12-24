# ADR-0057: Remover aifw assess eval

- Status: accepted; o item 2 foi revisto pelo [ADR-0087](ADR-0087-intake-documents.md)
- Date: 2026-12-10
- Impact: L2
- Change: `remove-assess-eval`
- Amends: ADR-0033 (comando `assess eval` e as suítes de `evals/assessment/`)

## Contexto

`aifw assess eval --feature <recurso>` roda as suítes de `evals/assessment/` contra o Decider. Uso real conferido: só foi usado em desenvolvimento, em outubro, e nada o chama (nem hook, nem skill, nem gate). Só `cli.py` importa `assessment_eval.py` e só o teste dele lê `evals/assessment/`. O relatório da sombra e os vereditos seguem outro caminho (`assessment.report`, `render_report`, `record_verdicts`) e não dependem do eval.

## Decisão

1. Remover `aifw assess eval`, `assessment_eval.py`, `test_assessment_eval.py` e `evals/assessment/`.
2. Manter `assess report` (o aviso de início de sessão e a skill o usam, e é o único jeito de ver os ids para `assess verdict`) e `assess verdict`.
3. Sem comando "deprecated" nem flag: o comando some do argparse, como no ADR-0047.
4. `REQ-ASSESSOR-SHADOW-METRICS` fica só com o relatório; o cenário perde a parte do eval.

## Alternativas descartadas

- Comando "deprecated" que apenas avisa: mantém código e testes sem uso.
- Manter o eval só para trocar de modelo: não foi usado desde outubro; reintroduzir quando houver necessidade real.
- Remover também `assess report`: perderia o aviso de início de sessão e os ids dos vereditos.

## Consequências

- Perde-se a forma de medir o Decider depois de trocar o modelo. Risco aceito: os registros `.aifw/assessments/` e o relatório continuam.
- `aifw assess eval` passa a falhar com erro do argparse.

## Rollback

Reverter o commit da mudança. Nenhum dado migra.
