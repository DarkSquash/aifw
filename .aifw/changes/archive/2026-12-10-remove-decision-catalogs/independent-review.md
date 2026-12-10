## Adversário

Rodada 2. Escopo: o diff não staged desde a rodada 1 (`docs/routing.md`, `docs/decisions/ADR-0013-skill-delegation.md`, remoção de `profiles/flutter-mobile/decisions/state-management.yaml`, `evidence/tests.txt`), contra os achados de `evidence/independent-review-1.md`, a spec `specs/task-assessor.delta.yaml`, a seção Acceptance de `proposal.md` e o ADR-0058.

### Achados da rodada 1

- Achado 1 (`docs/routing.md:48` listava `decisions`): corrigido. A linha agora lista só `impasse`, `context`, `intake` e `traceability`, igual a `FEATURES`. `grep -n decisions docs/routing.md` só encontra o link para `decisions/ADR-0023` (linha 61).
- Achado 2 (catálogo órfão `profiles/flutter-mobile/decisions/`): corrigido. O arquivo foi apagado e a pasta não existe mais. Nada aponta para ela: `grep -rIn "flutter-mobile/decisions\|state-management.yaml\|flutter-state-management"` fora de `.git` só encontra a evidência e a revisão desta mudança, os logs de execução e `tasks.yaml:91`, que lista a pasta como alvo. `profile.yaml` e `README.md` do profile não citam a pasta. O wheel do CI é montado a partir de um checkout limpo (`.github/workflows`, `python -m build`), então não leva mais o arquivo.
- Ressalva da rodada 1 sobre o ADR-0013: tratada. O status agora diz que os itens 3 e 4 foram substituídos pelo ADR-0058, com link, e o arquivo `ADR-0058-remove-decision-catalogs.md` existe.

### Regressão

Verificado com `PYTHONPATH=<worktree>/python`:

- Suíte completa: `3016 passed`.
- `map check` e `resolve check`: `current: true`. `claude check`: `findings: []`. O `profileDigest` não mudou com a remoção, porque `policy.py` só calcula o digest a partir de `profile.yaml`.
- Nenhum teste nem script lê a linha `Status:` dos ADRs, então o texto mais longo no status do ADR-0013 não quebra nenhuma verificação.

Nenhuma das correções introduz erro.

### Ressalvas (não reprovam)

- `evidence/build.txt` (linhas 104 e 241) é do estado da rodada 1 e ainda mostra `state-management.yaml` dentro do wheel. A pasta `build/` local, que o git ignora, também guarda uma cópia antiga em `build/lib/aifw/data/profiles/flutter-mobile/decisions`. Um `python -m build` rodado nesta pasta sem limpar `build/` pode levar o arquivo de volta para o wheel local. O CI não é afetado, porque parte de um checkout limpo. Convém refazer `build.txt` e `verify-wheel.txt` depois de apagar `build/`. Não rodei o build porque o hook nega ao revisor comandos que gravam arquivos.
- O item 3 do ADR-0013 também fala na revisão pela skill `code-review` (eixo Standards), parte que continua valendo. Pela nota no status, o item 3 inteiro foi substituído, o que é mais amplo que o necessário. Isso afeta só a leitura do histórico, sem efeito no comportamento.

Nenhum achado provado nesta rodada.

## QA

Rodado com `PYTHONPATH=<worktree>/python` sobre o diff completo contra HEAD c3e10a1.

### Critérios de aceitação (`proposal.md`)

- `aifw decision` e `aifw principle` ausentes da CLI: `aifw --help` não lista os dois, e `aifw decision list` e `aifw principle list` falham com `invalid choice` (reexecutado). Evidência gravada: `evidence/removed-commands.txt`.
- Sem referências fora das exceções: `grep` reexecutado por `catalogs`, `decision-catalogs`, `principle-catalogs`, `decision recommend/list/approve`, `principle list`, `suggest-signals/suggest_signals`, sem `archive/`, `docs/plans/`, `build/`. Sobram só ADRs 0005/0007/0013/0029/0057, CHANGELOG, `docs/migrations.md`, retratos de adoção (`.aifw/adoption/discovery.json`, `docs/architecture/discovered.md`), registros de execução (`.aifw/runs`, `.aifw/assessments/*.jsonl`) e o próprio material da mudança. `.aifw/catalog.yaml` e `PROJECT_MAP.md` só citam o nome do arquivo `ADR-0005-global-decision-catalogs.md`, que continua existindo. Links para `docs/decision-catalogs.md` e `docs/engineering-principles.md` só restam em `discovery.json`. Evidência: `evidence/acceptance-grep.txt`.
- `SCN-ASSESSOR-LEGACY-DECISIONS`: coberto por `tests_python/test_assessment_legacy_decisions.py` (3 testes: manifesto com `decisions` valida e carrega; nenhum lembrete cita `decisions` mesmo com `decisions.jsonl` cheio; `evaluate`, `record_verdicts` e o parser de `assess eval/verdict --feature decisions` recusam). `schemas/project-manifest.schema.json:70-71` mantém `decisions` no enum, descrito como ignorado. `FEATURES` sem `decisions`. Evidência: `evidence/scenario-tests.txt`; `traceability.yaml` liga REQ, SCN, teste e evidência.
- Gates verdes, reexecutados: suíte `3016 passed`; `ruff check` limpo; `ruff format --check` (398 arquivos já formatados); `generate_cli_reference.py --check`, `map check`, `resolve check` ok; `claude check` com `findings: []`. Build e `verify_wheel.py`: `evidence/build.txt` e `evidence/wheel-contents.txt` agora têm 0 ocorrências de `state-management`, `decision-catalogs`, `principle-catalogs` e `catalogs.py` (a ressalva da rodada 2 sobre build antigo está resolvida); `evidence/verify-wheel.txt` termina com `commands: 12` em venv isolado. Não refiz o build (o hook nega).

### Eixo Spec

REQ-ASSESSOR-LEGACY-DECISIONS atendido e provado. Sem comportamento extra: o diff em `python/` só remove (5 arquivos, +5/-368 linhas, `catalogs.py` apagado). `tasks.yaml` com todas as tarefas `done`, e os `paths` batem com o diff, inclusive `docs/routing.md`, `ADR-0013` e `profiles/flutter-mobile/decisions`.

### Documentação e artefatos derivados

ADR-0058 criado (Supersedes 0005/0007/0029, Amends 0013); status dos ADRs antigos atualizados; CHANGELOG (linha 33) e `docs/migrations.md` (item 5) com a nota de migração, incluindo o aviso de que um profile com `decisions/` próprio fica sem leitor. README, HOW_TO_USE, docs/cli, architecture, claude-code, project-intake e routing atualizados. `docs/cli-reference.generated.md` e `PROJECT_MAP.md` regenerados e conferidos pelos `--check`. Cópias `.claude/` regeneradas a partir dos templates, com `claude check` limpo.

### Eixo Standards

Sem violação de padrão documentado: ruff limpo, remoção sem código novo além de um teste enxuto que reutiliza as fixtures de `test_assessment`. Nenhum smell relevante no diff. O teste importa `project` e `set_spec` de outro módulo de teste com `noqa`, acoplamento menor sem efeito.

### Ressalvas (não reprovam)

- O ADR-0013 teve o item 3 marcado inteiro como substituído, mais amplo que o necessário (nota da rodada 2). Só afeta a leitura do histórico.
- O build/wheel não foi refeito por mim; confiei na evidência gravada, que bate com o conteúdo do repositório.

Resultado: aprovado
