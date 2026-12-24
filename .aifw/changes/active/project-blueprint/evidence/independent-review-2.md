# Revisão independente — rodada 2

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 5f2ce107-5d0b-4460-92e9-cd178297a918

Escopo: só a correção dos três achados da rodada 1 (`evidence/independent-review-1.md`) e defeitos que ela tenha criado, no diff desde a revisão anterior. Nenhum achado provado.

Achados da rodada 1, todos corrigidos. Reproduzido chamando `blueprint_sections` (`python/aifw/intake.py:77-89`):

1. Título dentro de bloco cercado: um bloco com `## Padroes` já não cria a seção.
2. Título `#` depois da última seção vazia: a seção sai vazia.
3. `#42 ...` e `#0055FF ...`: contam como texto.

Também conferidos sem defeito: `## Dados ##`, `## C#`, seção só com subtítulo, cerca indentada em lista e cerca de quatro crases com três dentro. `tests_python/test_intake_blueprint.py`: 21 passaram.

Ressalvas (borda de Markdown, não reprovam):

- Linha que começa com código inline de três crases, seguida mais adiante de um bloco cercado, engole as seções entre as duas (`intake.py:81`). Reproduzida: `Padroes` e `Riscos` somem. O efeito é visível: o mapa sai `invalid` e cita as seções.
- Não reproduzidas, só lidas no regex: o fechamento da cerca aceita texto depois do delimitador; cerca sem fechamento não é reconhecida e um `##` dentro dela volta a contar; `<!--` literal dentro de cerca, com `-->` depois, apaga o trecho entre os dois; título com um a três espaços antes não é reconhecido (anterior ao diff); linha de código indentado com quatro espaços começando por `# ` não conta como texto.
- `generate_cli_reference.py --check` não foi rodado (o hook nega a revisor); o texto da ajuda em `cli.py` e em `docs/cli-reference.generated.md` foi conferido por leitura. Suíte completa, lint, formato e build não foram rodados.

## QA

Base `origin/main` a2fcc61, HEAD b467149, código da worktree (`.venv/Scripts/python`).

### Defeito (reprova)

`HOW_TO_USE.md:179` diz: "Se a stack ainda não foi decidida, omita `--python`. O agente faz discovery/research e recomenda uma opção depois do intake." A mudança tornou a ordem falsa: a seção "Tecnologia e arquitetura" (linguagem, frameworks, banco, partes do sistema) é exigida para o intake ficar completo e para `intake approve` (`python/aifw/intake.py:176-177`, `templates/project-blueprint.md:15-17`), e a entrevista recomenda a tecnologia em rodadas antes da aprovação (`templates/claude/skills/aifw-workflow/references/intake-impasse.md:15` e `:20`; ADR-0091, "definir o projeto inteiro no começo"). Correção: dizer que a recomendação sai na própria entrevista, antes da aprovação.

### Critérios de aceitação

| Critério | Evidência |
| --- | --- |
| `pending` sem arquivo, `invalid` com as sete no modelo copiado, `invalid` só com a vazia, `current` preenchido | `tests_python/test_intake_blueprint.py::test_status_names_the_missing_sections` (projeto novo e existente) |
| `intake approve` sem mapa `current` dá `NOT_READY`, cita o que falta, não altera o Charter | `::test_approval_needs_the_blueprint` (sem arquivo e com seção vazia; compara os bytes do Charter) |
| Charter aprovado antes continua `charterApproved`, incompleto só pelo mapa | `::test_a_project_approved_before_keeps_its_approvals` |
| Criar o mapa não deixa a adoção `stale` | mesmo teste; `python/aifw/discovery.py:11` |
| Modelo em `template list` e no pacote | `aifw template list` rodado: lista `project-blueprint.md`; wheel gerado agora contém `aifw/data/templates/project-blueprint.md`; `scripts/verify_wheel.py:60` |
| Suíte, lint, formato, referência da CLI, build | ver "Verificação" |

Cenários `SCN-AIFW-INTAKE-BLUEPRINT-STATUS`, `-APPROVE` e `-LEGACY`: cobertos pelos três testes acima. `spec validate` e `spec analyze`: sem achados, 3 de 3 cenários verificados, 2 de 2 tarefas concluídas.

Eixo Spec: os cinco itens do escopo estão entregues (modelo, avaliação, aprovação, entrevista, regras nas skills); nada fora do pedido visto.

### Verificação

Refeita sobre a2fcc61:

- `ruff check .` e `ruff format --check .` (245 arquivos) passam; `python -m build --no-isolation` gerou sdist e wheel; `map check` current; `context check` pass.
- `aifw validate --change project-blueprint --write` com `.venv/Scripts` à frente no PATH: `tests` (suíte), `build`, `lint`, `typecheck`, `manifest`, `project-map`, `context-integrity` e `secret-scan` passam. A primeira rodada, sem esse PATH, não executou a suíte (o `python` 3.14 do PATH não tem `pytest-xdist`).
- `cli-docs` falha no gate por ambiente: o `python` do PATH importa o `aifw` da pasta principal, e o da `.venv` é 3.11. Comparação em memória com Python 3.14 e o código da worktree (`render()` do script contra o arquivo, sem gravar): igual.
- `session-conformance` falha: "a turn ended with unverified code despite the Stop warning: tests_python/test_project_work_rules.py" (sessão 8dd94fd4). É registro da sessão, não do diff; o agente principal precisa verificar o arquivo e validar de novo.
- `verify_wheel.py` com o wheel instalado não foi repetido (só a evidência anterior em `evidence/tests.txt`).

### Eixo Standards

Fontes: `AGENTS.md`, `CONSTITUTION.md`, ADR-0079 (`SKILL.md` do workflow com 11.700 caracteres, no limite exato), ruff. Não há `CODING_STANDARDS.md` nem `CONTRIBUTING.md`. Nenhuma violação dura. Juízo, sem reprovar: a lista de seções exigidas lê os títulos do modelo com um segundo regex (`intake.py:118`), diferente do de `blueprint_sections` (possível Duplicated Code).

### Textos em vigor

Procurados fora de `changes/`: `intake approve`, `approve_workspace`, `assess_intake`, `intake status`, `charter`, `intake`, `entrevista`, `grill`, `agentAssessments`, `brownfield-mapping`, `avaliação`, `ready`, `complete`, `pronto`, `template list/copy`, `templates/`, `discovered.md`, `GENERATED`, `/aifw new|adopt`, `stack`, `recomenda`, `depois do intake`, ADRs 0013, 0016, 0017, 0027, 0050, 0076, 0079, 0088 e as specs atuais (`aifw-control-plane`, `claude-subagents`, `agent-autonomy`, `task-assessor`). Achado: só o de `HOW_TO_USE.md:179`, acima. CHANGELOG (com "Atenção ao atualizar"), `migrations.md`, ADR-0091 e referência da CLI acompanham a mudança.

### Ressalvas

- `docs/project-intake.md:5-17`, "Decisões humanas obrigatórias", não cita funcionalidades e ordem de entrega, padrões nem integrações; a seção "Mapa do projeto" mais abaixo as cita.
- `HOW_TO_USE.md:188` ainda cita "princípios" nas avaliações do intake; anterior a esta mudança (ADR-0013).
- `evidence/tests.txt` registra a suíte sobre 4140ea0, anterior à base atual.
- `change.yaml` (`status: ready`) está modificado e não commitado.

Resultado: reprovado
