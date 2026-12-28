# Revisão independente: graphify-scope

Revisor único (L2 SAFE, impacto L1): eixos Spec e Standards mais QA. HEAD 73e6ab1 contra origin/main.

## QA

### Gates

- `aifw validate --change graphify-scope --write --json` (código da worktree), uma vez: `status: blocked`, saída 2. Passaram `cli-docs`, `context-integrity`, `lint`, `manifest`, `project-map`, `secret-scan` e `typecheck`. Só `tests` falhou, por tempo: `pytest -q -n auto` passou de 600 s. Registro em `evidence/validation.json`.
- Suíte em três partes em sequência (arquivos `tests_python/test_*.py` por `NR%3`, `-n 4`, os 70 arquivos cobertos): 1290 passed (340 s), 1392 passed (206 s), 599 passed (304 s). Total 3281 passed, 0 falhas. As saídas ficaram só nos arquivos temporários da sessão; o revisor não grava em `evidence/`.
- `ruff format --check` (passo da CI) nos quatro arquivos Python alterados: já formatados.
- O gate `tests` segue registrado como falha: antes do archive é preciso um `validate` que passe, com o PC livre. Outras sessões rodavam pytest ao mesmo tempo.

### Critérios de aceitação

| # | Critério | Evidência | Situação |
| --- | --- | --- | --- |
| 1 | Grafo sem arquivos da ferramenta | `evidence/graph-scope.txt` (graphify 0.9.107 real, 145 para 32 nós); reproduzido pelo revisor em projeto descartável (18 nós, sem `--force` continuam 18; os da ferramenta saem numa reconstrução) | coberto |
| 2 | Linhas da pessoa ficam, repetir não muda, grafo antigo refeito uma vez | `test_existing_graph_is_forced_once_and_keeps_the_persons_lines`, `test_second_run_skips_update_and_reinstalls_hook`, `test_one_missing_line_keeps_exclude_before_include` | coberto, ver R2 e R3 |
| 3 | Arquivo ilegível ou não gravável não derruba o `enable` | `test_broken_graphifyignore_is_a_note_not_a_crash` (`not-utf-8`, `not-writable`) | coberto |
| 4 | README sem profile inexistente | `README.md:155`; `profiles/` só tem `python` | coberto |
| 5 | Cópias sem caminho de código nem passo do aifw; regra de hook e permissões vale | `test_skill_rules`; Grep em `templates/claude`; `templates/claude/agents/aifw-security.md:26` | coberto, ver R5 (a segunda metade não tem teste) |

Na evidência do critério 1, o grafo de antes já não tinha nó de `.claude/settings.json`; para ele a prova é só a linha no `.graphifyignore`.

### Cenários do delta

- SCN-GRAPHIFY-ENABLE: `test_happy_path_in_git_project`, `test_second_run_skips_update_and_reinstalls_hook`.
- SCN-GRAPHIFY-ENABLE-ABSENT: `test_absent_from_path_skips_everything`.
- SCN-GRAPHIFY-ENABLE-SKIPS: `test_core_hooks_path_skips_hook_install`, `test_no_git_dir_skips_hook_install`, `test_existing_graphify_out_keeps_gitignore_but_still_updates`, `test_executable_found_inside_the_project_is_not_run`, `test_no_graphify_option_in_process_cli`, `test_no_graphify_parameter`.
- SCN-GRAPHIFY-SCOPE: os três testes dos critérios 2 e 3 e `test_forced_update_failure_names_the_forced_command`.
- SCN-WORK-SKILL-RULES: `tests_python/test_project_work_rules.py::test_skill_rules`.

### Precedência no `.graphifyignore`

Sonda só de leitura, com `ignore_local_logs` sobre texto em memória e o `_is_ignored` do graphify instalado, em caminhos reais da worktree. A segunda chamada não acrescentou nada em nenhum caso.

- Vazio, só linhas próprias, só `.aifw/*`, só as negações, tudo menos `.aifw/*`, arquivo com BOM: Charter, specs aceitas e código ficam; `aifw.yaml`, `catalog.yaml` e `aifw-qa.md` saem.
- Pessoa com `.aifw/`: Charter e specs ficam fora (previsto no ADR-0103).
- Pessoa que excluía só o Charter ou só as specs: voltam ao grafo (R3).
- Negações escritas à mão antes de `.aifw/*`: Charter e specs ficam fora e não são corrigidos (caso artificial).

### Chamadores de `ignore_local_logs`

Iguais. `claude.py:221`, `claude.py:267` e `workspace.py:217` usam os padrões (`.gitignore`, mesmo cabeçalho, mesma mensagem de erro) e nenhuma entrada deles começa com `!`, então a condição nova não os alcança.

### Textos em vigor

Termos procurados no projeto: `graphify`, `graphifyignore`, `ignore_local_logs`, `graph built`, `graph already exists`, `profiles Web`, `Flutter Mobile`, `--web`, `--flutter`, `uv tool install --force`, `próprio aifw`, `pós-merge`, `lembrete`, `repositório do aifw`, `python/aifw`, `shell.py`, `indirect.py`, `passam a permitir`, `Preparar o ambiente`, `uv sync`.

- Nenhum texto em vigor tornado falso pela mudança. `specs/current/claude-graphify.yaml` e `project-work-rules.yaml` ainda trazem o texto antigo, que os deltas substituem no archive.
- ADR-0045 foi emendado; o ADR-0077 (o que o `disable` não desfaz) continua verdadeiro. CHANGELOG com "Atenção ao atualizar" e `docs/migrations.md` presentes.
- Anterior à mudança: `docs/cli.md:60` ainda fala em "Profiles Web" (fora do critério 4, que é só o README).

### Eixo Spec

Nada pedido ficou sem implementação nos critérios e cenários, e não há comportamento não pedido. A sobra está em R1.

README e HOW_TO_USE para quem só quer adotar: o README ficou correto (instalação, `/aifw new|adopt`, caminho manual com `aifw claude enable`; o desenvolvimento do aifw está em seção própria). No HOW_TO_USE o caminho manual e a instalação estão corretos, salvo R1. `intake approve` e `adopt approve` negados ao agente conferem com `python/aifw/shell.py:119-120`.

### Eixo Standards

Sem violação de padrão documentado (`ruff`, `AGENTS.md`). Smell, só juízo: nome enganoso (Mysterious Name), porque `ignore_local_logs` agora também grava o `.graphifyignore` com as exclusões do grafo.

### Ressalvas

- R1. `HOW_TO_USE.md:124-133`, "Atualizar o ambiente local", continua com passos que só valem no repositório do aifw (`uv sync --locked --extra dev`, pytest, `generate_cli_reference.py`, build), sem dizer isso e antes das seções de primeiro uso. O texto é anterior à mudança, mas o escopo da proposta era separar uso de desenvolvimento. Num projeto Python de quem adota, o `uv sync` mexeria no ambiente dele. Vale mover para "Desenvolver o próprio AIFW".
- R2. Grafo antigo nem sempre é refeito pelo `enable` (`claude.py:229-230`): se o `.graphifyignore` já veio versionado (clone, outra máquina, o próprio aifw depois deste merge) ou se o `update --force` falhou uma vez, o `enable` seguinte responde "graph already exists". Os nós saem na próxima reconstrução com código alterado (hooks do graphify, verificado com `graphify update .`) ou com `graphify update . --force`. A frase "um grafo existente é refeito uma vez" (`docs/migrations.md`) só vale quando o `enable` acrescenta linhas.
- R3. Exclusão da pessoa para `.aifw/charter.yaml` ou `.aifw/specs/` é desfeita pelas negações acrescentadas depois dela. O ADR-0103 só descreve o caso da pasta `.aifw/` inteira.
- R4. Pela leitura do código do graphify (não testado), `--force` faz reconstrução completa: dispensa a trava contra grafo menor e aplica também o `.gitignore`, podendo tirar uma pasta ignorada pelo git que a pessoa tinha posto no grafo de propósito.
- R5. `aifw-security.md` perdeu a lista dos arquivos do núcleo do hook; `shell.py` e `indirect.py` não têm "hook" no nome. O gatilho do revisor e o `.aifw/permissions.yaml` continuam citando os arquivos. Nenhum teste protege a linha nova.
- R6. Resta texto específico do aifw em `templates/claude/agents/aifw-qa.md:14` ("a suíte leva uns 4 min"), anterior à mudança; não é caminho nem passo.
- R7. `design.md` está só com os títulos. No ADR-0103, "o resto vinha dos arquivos da ferramenta" exagera: a evidência mostra `PROJECT_MAP.md`, `docs/` e `contracts/` entre os demais nós.

Resultado: aprovado com ressalvas
