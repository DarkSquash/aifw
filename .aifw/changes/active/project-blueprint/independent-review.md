# Revisão independente

Adversário, rodada 2 (gemini-4-neon-high): nenhum achado provado, os três da rodada 1 corrigidos, ressalvas só de borda de Markdown. Ver [evidence/independent-review-2.md](evidence/independent-review-2.md).

## QA

Rodada de correção sobre o HEAD b7e07f1: conferido o diff desde b467149. Fora de `.aifw/changes/`, ele muda só `HOW_TO_USE.md`, `docs/cli.md` e `docs/project-intake.md`; código, testes, templates e specs não mudaram.

### Correção

- Defeito anterior corrigido: `HOW_TO_USE.md:179` diz agora que o agente recomenda a stack "na entrevista do intake, antes da aprovação do mapa". Confere com `templates/claude/skills/aifw-workflow/references/intake-impasse.md` ("Entrevista": rodadas com resposta recomendada, `intake approve` só ao fim) e com `python/aifw/intake.py`, `approve_workspace` (exige o mapa `current`).
- `docs/cli.md:39` usa a mesma ordem.
- Ressalva anterior atendida: `docs/project-intake.md` diz agora que funcionalidades, arquitetura, padrões, integrações e publicação ficam no mapa.

### Critérios de aceitação

| Critério | Evidência |
| --- | --- |
| `pending` sem arquivo, `invalid` com as sete no modelo copiado, `invalid` só com a vazia, `current` preenchido | `tests_python/test_intake_blueprint.py::test_status_names_the_missing_sections` (SCN-AIFW-INTAKE-BLUEPRINT-STATUS) |
| `intake approve` sem mapa `current` dá `NOT_READY`, cita o que falta, não altera o Charter | `::test_approval_needs_the_blueprint` (SCN-AIFW-INTAKE-BLUEPRINT-APPROVE) |
| Charter aprovado antes continua aprovado, incompleto só pelo mapa | `::test_a_project_approved_before_keeps_its_approvals` (SCN-AIFW-INTAKE-BLUEPRINT-LEGACY) |
| Criar o mapa não deixa a adoção `stale` | mesmo teste; `python/aifw/discovery.py` |
| Modelo em `template list` e no pacote | `scripts/verify_wheel.py`; `evidence/tests.txt` (verify_wheel pass); rodada anterior conferiu `template list` e o wheel |
| Suíte, lint, formato, referência da CLI, build | gates `tests`, `lint`, `build` e `cli-docs` de `evidence/validation.json`, gravado depois deste parecer; formato: `ruff format --check .` na rodada anterior, sem código alterado desde então |

### Textos em vigor

Procurados em docs, README, `HOW_TO_USE.md`, `CONSTITUTION.md`, CHANGELOG, templates, `python/`, `profiles/`, `schemas/` e `.aifw/specs/current/`: `depois do intake`, `após o intake`, `posteriormente`, `depois da aprova`, `recomend`, `discovery/research`, `stack (ainda|não)`, `--python`, `technicalPreference`, `agent-recommend`. Nenhum texto em vigor falso. `ADR-0006` item 7 ("recomendem a stack depois") fala de depois do `init` e continua verdadeiro.

Standards, nas linhas da correção: nenhuma violação dos padrões do repositório nem smell.

### Ressalvas

- `origin/main` avançou para a65c8b0 (#77). O merge de teste não tem conflito e o `SKILL.md` do workflow fica com 11.698 de 11.700 caracteres; a suíte não rodou sobre a árvore mesclada.
- `HOW_TO_USE.md`, passo 5 do fluxo, ainda cita "princípios" nas avaliações do intake; anterior a esta mudança.
- `evidence/tests.txt` registra a suíte sobre 4140ea0; o registro atual é o do gate `tests`.
- Bordas de Markdown do adversário, em `evidence/independent-review-2.md`.

Resultado: aprovado com ressalvas
