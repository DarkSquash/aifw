# ADR-0057: Remover os catálogos de decisão e de princípios

- Status: accepted
- Date: 2026-12-10
- Impact: L2
- Change: `remove-decision-catalogs`
- Supersedes: ADR-0005 (catálogos globais de decisão), ADR-0007 (catálogo contextual de princípios) e ADR-0029 (sinais dos catálogos sugeridos em modo sombra)
- Amends: ADR-0013 (a revisão de princípios pela skill `code-review` deixa de ler `principle-catalogs/`)

## Contexto

Os comandos `aifw decision list/recommend/approve` e `aifw principle list`, o módulo `python/aifw/catalogs.py` e as pastas `decision-catalogs/` e `principle-catalogs/` não têm uso real. No repositório do próprio AIFW não existe `.aifw/decisions/` nem `.aifw/decision-cases/`, e a avaliação `decisions` do Decider (ADR-0029) tem um único registro, de teste, em 2026-10-18. As decisões reais do projeto vivem nas ADRs de `docs/decisions/`.

Antes do corte, o uso foi conferido no código:

- `intake`, `adopt`, `hooks`, `map`, `resolve`, `gates` e o `install_template` não importam `catalogs.py` nem leem as pastas. O `catalog.yaml` que o intake e o map usam é o catálogo de entidades, outro conceito.
- Dependem dos catálogos: a CLI, `assessment.suggest_signals` (`decision recommend --suggest-signals`), `assessment_eval.run_decisions` (`assess eval --feature decisions`), o empacotamento (`setup.py`, `MANIFEST.in`, `scripts/verify_wheel.py`), a skill `aifw-workflow` e o subagente `aifw-qa`, que citam `principle-catalogs/` como fonte do eixo Standards.

`schemas/project-manifest.schema.json` aceita `decisions` em `spec.assessment.features`, e projetos existentes podem ter essa entrada no `aifw.yaml`.

## Decisão

1. Remover os comandos `decision list`, `decision recommend`, `decision approve` (também da lista `APPROVALS`) e `principle list`, o módulo `catalogs.py`, as pastas `decision-catalogs/` e `principle-catalogs/` e os schemas `decision-catalog`, `principle-catalog`, `decision-record` e `decision-case`.
2. Remover a avaliação `decisions` do Decider: `suggest_signals`, o registro, os vereditos, as perguntas e o lembrete dela em `assessment.py`, `run_decisions` e `evals/assessment/decisions-cases.yaml`. `decisions` sai de `FEATURES`.
3. `decisions` fica no enum de `spec.assessment.features` do schema, descrito como ignorado, para que um `aifw.yaml` antigo continue válido. Nada lê a entrada. Fica o requisito `REQ-ASSESSOR-LEGACY-DECISIONS` em `task-assessor`, com teste de compatibilidade. Nenhuma migração edita o `aifw.yaml` de um projeto; o deste repositório perde a entrada.
4. O eixo Standards da revisão (skill `aifw-workflow` e subagente `aifw-qa`) passa a usar só os padrões documentados do repositório e a lista de smells da skill `code-review`.
5. O hook continua protegendo `.aifw/decisions/`. Os registros que um projeto já aprovou são decisão humana ligada a ADR, e proteger contra escrita silenciosa continua tendo valor. O núcleo do hook não muda.
6. ADR-0005, ADR-0007 e ADR-0029 passam a "substituído pelo ADR-0057". Os planos antigos em `docs/plans/` e os retratos gerados pela adoção (`docs/architecture/discovered.md`, `.aifw/adoption/discovery.json`) ficam como histórico.

## Alternativas descartadas

- Manter só `principle list`: a lista não é usada por nenhum comando, e a skill `code-review` já traz smells e lê os padrões do próprio repositório.
- Manter os catálogos como documentação: duplica o que as ADRs do projeto registram, sem um comando que os leia.
- Tirar `decisions` do enum do schema: um `aifw.yaml` antigo passaria a falhar na validação.

## Consequências

- Um projeto que usava `decision approve` perde o comando. Os arquivos em `.aifw/decisions/` continuam no lugar e protegidos pelo hook. A decisão nova vira uma ADR.
- `assess eval --feature decisions` e `assess verdict --feature decisions` passam a recusar o valor. O arquivo `.aifw/assessments/decisions.jsonl` de um projeto fica sem leitor.
- O eixo Standards perde a lista global de princípios. Os padrões passam a vir só do repositório revisado.
- A nota de migração em `docs/migrations.md` e no CHANGELOG descreve o corte.

## Rollback

Reverter o commit (ou commits) da mudança e rodar `aifw claude enable` para regenerar a skill e o subagente. Nenhum formato persistido muda: `.aifw/decisions/` e `.aifw/decision-cases/` nunca são apagados, e o `aifw.yaml` com `decisions` vale nos dois schemas. `docs/cli-reference.generated.md` e `PROJECT_MAP.md` voltam com o revert ou são regenerados com `scripts/generate_cli_reference.py` e `aifw map build`.
