## Adversário

### Escopo revisado

Rodada de correção. Revisei o diff desde `evidence/independent-review-1.md`, que são três frases:

- `docs/decisions/ADR-0057-remove-unused-profiles.md:29`, seção Consequências.
- `.aifw/changes/active/remove-unused-profiles/design.md:26`.
- `HOW_TO_USE.md:156`, a ressalva R2.

Conferi se o A1 foi corrigido e se essas edições quebram alguma coisa. Não refiz a caça no código já revisado.

### Achado A1 da rodada anterior

Está corrigido. O ADR-0057:29 agora diz "falha em `aifw resolve` com erro claro (`aifw validate` não lê os perfis)". O design.md:26 diz "passa a falhar em `aifw resolve` até tirar o perfil (o `validate` não lê os perfis e não falha)". As duas frases batem com o comportamento provado na rodada 1:

- `resolve` sai com 1 e `POLICY_CONFLICT`.
- `validate --level L0` sai com 0.
- `gates.validate_workspace` não lê `spec.profiles`, e o único chamador de `policy.resolve_workspace` é a ação `resolve` (`cli.py:526`).

Elas também batem com REQ-AIFW-REMOVED-PROFILE, que só exige a falha na resolução.

### Edições novas

- `HOW_TO_USE.md:156`: a frase não promete mais "catálogos de decisão" para Riverpod ou Bloc, então a R2 está resolvida. Não sobrou outra menção a catálogo de gerência de estado em `HOW_TO_USE.md`, `README.md` nem `docs/*.md`.
- Artefatos derivados: `aifw map check` dá `current: true`. A suíte `pytest tests_python` inteira passou: 3018 passed.

### Achados

Nenhum achado provado.

### Ressalvas (não reprovam)

- `HOW_TO_USE.md:156` ficou redundante: "O agente analisa o projeto e recomenda padrões pela análise do projeto". É só redação, não muda o comportamento.
- As ressalvas R1, R3, R4, R5 e R6 da rodada 1 continuam valendo como estavam (R6: design.md:14 diz "não existe mais nesta versão" e o código diz "não existe nesta versão"). Nenhuma delas reprova.

## QA

Revisor: `aifw-qa`, segunda etapa, depois do adversário. Perfil de revisão completo. O diff revisado é o `git diff HEAD` atual, com as três correções de texto já dentro. `python -m aifw` neste ambiente aponta para o checkout principal; as verificações abaixo usaram `PYTHONPATH=<worktree>/python` (o pytest já usa o worktree por `pythonpath = ["python"]` no `pyproject.toml`).

### Critérios de aceitação (proposal.md)

| Critério | Evidência | Situação |
| --- | --- | --- |
| `profiles/` só tem `python/`; `docs/flutter-mobile.md` não existe | `ls profiles` devolve só `python`; `docs/flutter-mobile.md` consta como `D` no `git status` | coberto |
| `aifw init --flutter` e `--web` falham no argparse sem criar `aifw.yaml`; `--python` segue aplicando a receita | `python -m aifw init -h` (worktree) lista só `--existing` e `--python`; `init ... --web` sai com rc=1; `tests_python/test_cli.py:84` (falha sem criar `aifw.yaml`); `tests_python/test_audit_features.py` (parametrizado `python`, receita `pytest`); `tests_python/test_open_items.py:90` (`python-lint`) | coberto |
| Manifest com `profiles: [web-ts]` faz `resolve_workspace` falhar com `AifwError` que nomeia o perfil, sem gravar política | `python/aifw/policy.py` (`require(file.is_file(), ..., "POLICY_CONFLICT")` antes do `parse_profile`); `tests_python/test_policy.py::test_removed_profile_fails_before_writing` (`match="web-ts"` e ausência de `effective-policy.json`); cobre SCN-AIFW-REMOVED-PROFILE | coberto |
| grep de `flutter-mobile\|web-ts\|--flutter\|--web` fora de histórico não acha nada | Rodei o grep excluindo `archive`, `audits`, `plans`, ADR-0004/0006/0057, CHANGELOG, `migrations.md` e a pasta da mudança. Restam só: os testes que usam `web-ts` e `--web` de propósito (`test_cli.py:84`, `test_policy.py:80,82`), o id `decision:docs-decisions-adr-0004-flutter-mobile-profile-md` no catálogo e no `PROJECT_MAP.md` (nome do arquivo do ADR-0004, mantido como histórico) e logs de `.aifw/runs` e `.aifw/assessments` | coberto |
| pytest inteiro, ruff, `map check`, referência da CLI, `validate --change` | ver abaixo | parcial: falta só o `validate --change` |

### Gates

- pytest inteiro: `evidence/tests.txt` registra `3018 passed in 183.76s`. Reexecutei `test_policy.py` e `test_cli.py`: 57 passed.
- ruff: `ruff check .` passa ("All checks passed!"); `evidence/ruff.txt` registra também `62 files already formatted`.
- `aifw map check` (com o código do worktree): `current: true`, digest `d792fac8...`, igual ao cabeçalho do `PROJECT_MAP.md`.
- Referência da CLI: `scripts/generate_cli_reference.py` renderizado e comparado com `docs/cli-reference.generated.md`: idênticos (`True`). O `--check` direto foi negado pelo hook do revisor, então comparei o `render()` por import.
- `aifw validate --change remove-unused-profiles`: não rodei (grava `evidence/validation.json`, que o revisor não pode escrever) e a pasta `evidence/` ainda não tem `validation.json`. O agente principal precisa rodar antes do archive; é o único item da aceitação sem evidência gravada.

### Documentação e derivados

- ADR-0057 no formato do ADR-0047 (Status/Date/Impact/Change/Amends, contexto, decisão, alternativas, consequências, rollback); ADR-0004 com estado "substituído pelo ADR-0057"; ADR-0006 com a linha de emenda.
- CHANGELOG (Removido, em "Não lançado"), `docs/migrations.md` (nota de migração), README, HOW_TO_USE, `docs/cli.md`, `docs/existing-project-adoption.md`, `docs/quality-gates.md`, skill `/aifw` em `templates/`, caso `adopt-flutter` do eval (o `docs/decisions/ADR-0004-...` do outro caso continua existindo): todos coerentes com a remoção.
- `.aifw/catalog.yaml`, `PROJECT_MAP.md`, `docs/architecture/discovered.md` e `.aifw/adoption/discovery.json` sem os caminhos apagados.
- `.claude/` rastreado só tem `aifw-workflow` e os subagentes; a skill `aifw` de `templates/` não tem cópia no repositório, então nenhum hash de cópia precisa ser refeito.
- `traceability.yaml` liga REQ e SCN a design, teste e ADR-0057; `tasks.yaml` com as duas tarefas `done`.

### Eixo Standards

Padrões documentados: `AGENTS.md`, `CONSTITUTION.md`, `principle-catalogs/engineering-principles.yaml`. O diff é quase só remoção, no padrão do ADR-0047, sem abstração nova. Sem violação dura. Smells (juízo, não violação): nenhum relevante. `gate_recipe` e o bloco do `init` ficaram menores e o `Path` removido não deixou import sem uso (ruff passa).

### Eixo Spec

Nenhum requisito faltando ou parcial, nenhum comportamento além do pedido. `REQ-AIFW-REMOVED-PROFILE` e `SCN-AIFW-REMOVED-PROFILE` batem com o código e o teste (a mensagem cita o id e vem antes de gravar a política).

### Ressalvas (sem prova de falha, só limpeza)

1. `aifw validate --change remove-unused-profiles` ainda sem `evidence/validation.json` (acima).
2. `design.md:14` e a proposta citam "não existe mais nesta versão"; o código diz "não existe nesta versão do AIFW". Só o texto da mensagem difere; o id do perfil e o código de erro batem.
3. ADR-0057 diz "Amends: ADR-0004" enquanto o ADR-0004 diz "substituído pelo ADR-0057". Leve inconsistência de vocabulário; o ADR-0047 usa "Amends" do mesmo modo.
4. `HOW_TO_USE.md:156` ficou redundante, já apontado pelo adversário na rodada 2.

Resultado: aprovado com ressalvas
