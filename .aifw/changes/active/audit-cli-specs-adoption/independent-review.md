# Revisão independente — audit-cli-specs-adoption (rodada 2)

A rodada 1 reprovou com quatro achados provados e está em `evidence/independent-review-1.md`. As correções entraram no commit `eeb15af`. Nesta rodada, `aifw-security` e `aifw-adversary` revisaram em paralelo (ADR-0073) só o diff `76b45de..eeb15af` e os achados anteriores; devolveram a seção na resposta e o orquestrador transcreveu.

## Security

Modelo: Claude (fallback); conversation_id: n/a (o Neon estava indisponível: o `agy` devolveu `no output produced` em todas as tentativas).

Escopo: diff `76b45de..eeb15af` (`context.py` `require_relative` e `inside`, `claude.py` `hook_events`, `gates.py` `run_command`, `intake.py` `parse_charter_value` e os testes), o achado S1 da rodada 1, REQ-CONTEXT-LINKS e A15. Cenários rodados com o `.venv` do worktree (Python 3.14, Windows), interceptando `os.stat`, `os.lstat`, `os.readlink`, `os.scandir`, `os.listdir`, `ntpath.realpath` e `ntpath._getfinalpathname*` e anotando todo caminho que o `build_index` toca.

### S1 (rodada 1): corrigido

`inside()` chama `require_relative` antes do `resolve()`, com a mesma regra do `safe_path`. Foram testadas 13 formas em 4 lugares do documento (link inline, link de referência, `depends-on` e `sources`):

- Formas de rede (`\\host\share\x.md`, a forma com `%5C%5C`, `\/host/share/x.md`, `/\\host\share\x.md`, `\\?\UNC\host\...`, a forma codificada dela e `\\.\UNC\host\...`): todas dão `RESTRICTED_REFERENCE`, e nenhum caminho UNC chega a uma chamada ao sistema de arquivos.
- Formas com drive: em link, `C:\...`, `C:/...` e `C:x.md` são lidas como URL com scheme e descartadas sem acesso; em `depends-on` e `sources` dão `RESTRICTED_REFERENCE` sem acesso.
- Os 37 testes dos quatro arquivos alterados passam, entre eles `test_unc_link_is_rejected_before_touching_the_path`.

### Achados novos

Nenhum provado.

- `claude.py`: só aperta a validação do formato do `settings.json`, que falha com `POLICY_CONFLICT`.
- `gates.py`: o `except BaseException` mata a árvore de processos e repassa a exceção; nenhum caminho engole o erro.
- `intake.py`: o texto cru entra como item de lista, passa pelo schema e é gravado por `write_yaml`; não há injeção.

### Ressalvas (sem prova de exploração; não reprovam)

- Um caminho que começa com uma barra e não tem drive ainda passa por `require_relative` e é resolvido na raiz do drive local antes de ser rejeitado (link `/\pasta\x.md`; `/pasta/x` em `depends-on` ou `sources`). Há `stat` e `realpath` locais fora da raiz, sem leitura de conteúdo nem acesso de rede. O mesmo acontece no `safe_path` da `main` e no `../` que sai da raiz. Para fechar, basta recusar também um nome que comece com `/` em `require_relative`.
- As ressalvas da rodada 1 (`secrets.py` com CR sozinho, texto cru no achado, código sob `docs/`) não mudaram.

Não verificado: conexão SMB real (as chamadas ao sistema foram interceptadas); Linux e macOS; a suíte completa (só os quatro arquivos de teste alterados).

## Adversário

Modelo: Claude (fallback); conversation_id: n/a (o Neon estava fora: o `agy` devolveu `no output produced`).

Escopo: eixo Spec. Diff `76b45de..eeb15af` contra os três achados da rodada 1, REQ-AIFW-INTAKE-TEXT, REQ-HOOK-ENABLE-KEEP-USER, REQ-AIFW-GATE-TIMEOUT, REQ-CONTEXT-LINKS e os critérios A13 e A16. Cenários rodados numa pasta temporária com o `.venv` do worktree; os quatro arquivos de teste do diff deram 37 passed.

### Conferência dos achados da rodada 1

- **Achado 1 (`intake set` cortava o texto num campo de lista): corrigido.** `--field outcomes --value "Fechar a issue #123 em 1 hora"` grava o texto inteiro num item; `"Objetivo: reduzir o tempo"` também; uma lista YAML continua lista; o valor vazio é recusado pelo schema. Nenhum valor testado foi cortado sem aviso.
- **Achado 2 (`settings.json` com `hooks` nulo numa entrada): corrigido.** Com `{"hooks":{"Stop":[{"hooks":null}]}}`, com `hooks` texto e com `[null]`, `claude check` e `claude enable` saem com `POLICY_CONFLICT`, e o `doctor` termina o relatório com o erro no campo do Claude. Formas válidas continuam funcionando.
- **Achado 3 (Ctrl+C deixava o gate rodando): corrigido.** Com um gate que inicia um filho e um neto, um `KeyboardInterrupt` simulado dentro de `communicate()` chega a quem chamou, e o filho e o neto morrem.

### Regressões do diff desta rodada

Nenhuma com cenário que falha. O link UNC dá `RESTRICTED_REFERENCE` com o alvo; `/docs/b.md`, `docs\b.md` e `b.md` existentes não geram achado; `/missing.md` gera `BROKEN_REFERENCE`. O resultado do timeout não mudou.

Nenhum achado provado.

### Ressalvas (sem prova de regressão, não reprovam)

- Num campo de lista, um texto que não é YAML válido ainda falha com erro de YAML em vez de ser gravado como texto (`"Meta: tempo: 2h"`, `"* lojistas"`, `"[WIP] terminar"`). A `main` falha igual e o erro é explícito. REQ-AIFW-INTAKE-TEXT e A13 limitam a regra ao campo de texto.
- Num campo de lista, um texto entre aspas agora fica com as aspas.
- Um Ctrl+C durante o `communicate()` que vem depois do `kill_tree` no ramo de timeout não é tratado; sem efeito prático, porque a árvore já foi encerrada.

Não feito: suíte completa e Linux/macOS.

## Traços fracos apontados pelo `spec analyze`

Avisos, não bloqueios: SCN-AIFW-DISCOVERY-GIT (0,321) e SCN-CONTEXT-LINE-ENDINGS (0,397). Os testes ligados a eles são `tests_python/test_adoption.py` e `tests_python/test_context_links.py`.

## QA

Perfil de revisão: completo (eixo Standards, mais conferência de critérios, evidências, gates e documentação). Ambiente: worktree `elastic-gates-e9ad08`, HEAD `dc1cb1a`, Windows, Python 3.14 do `.venv`.

### Gates e comandos

- `aifw validate --change audit-cli-specs-adoption --json`, rodado uma vez: o gate `tests` (a suíte, `.aifw/gates.yaml`) passou, e também `build`, `cli-docs`, `context-integrity`, `lint`, `manifest`, `project-map`, `secret-scan` (já lendo `.aifw/changes/`, 0 achados), `session-conformance` e `typecheck`. `missingArtifacts` vazio. O único bloqueio é `independent-review`: falta a linha `Resultado:`, que este arquivo passa a ter no fim. Não rodei a suíte avulsa, porque o gate `tests` cobre o diff.
- `evidence/tests.txt`: `1780 passed in 234.48s` em `dc1cb1a`. O diff `eeb15af..HEAD` só mexe em `evidence/` e neste arquivo, então o código testado é o final.
- `ruff check .`: `All checks passed!`. `ruff format --check .`: `218 files already formatted`.
- `aifw spec validate audit-cli-specs-adoption`: `pass: true`, `findings: []`, cinco capabilities. `aifw spec analyze audit-cli-specs-adoption`: sem bloqueio, só os dois traços fracos abaixo. (Os subcomandos recebem o id posicional, não `--change`.)
- Não rodei `scripts/generate_cli_reference.py --check` à mão: o hook nega o comando a revisor. Ele é coberto pelo gate `cli-docs` (passou) e por `test_cli_reference_ignores_terminal_width_and_color` (`COLUMNS=80` e `200`, `FORCE_COLOR`).

### Critérios de aceitação contra evidência

| Critério | Evidência |
| --- | --- |
| A1 raiz, `init` aninhado, comandos sem projeto | `tests_python/test_cli_root.py`: `test_subfolder_uses_project_root`, `test_missing_root_and_nested_init`, `test_projectless_commands_run_outside_a_project`; código em `cli.py` `main` (`find_root`, `ROOTLESS`, `POLICY_CONFLICT`) |
| A2 saída 2 em bloqueio, 1 em uso | `test_verified_blockers_exit_2_and_bad_input_exits_1`; `specs.py` usa `BLOCKED`; `cli.py` `BLOCKERS` |
| A3 delta vazio, id repetido, delta que modifica o próprio requisito | `test_spec_validation.py`: `test_empty_delta_blocks`, `test_delta_cannot_add_ids_taken_by_accepted_specs`, `test_accepted_specs_are_not_revalidated_among_themselves` |
| A4 seção do artefato | `test_section_is_found_below_the_title_and_counts_subheadings` (título com "rollback", subtítulo `###`, seção vazia) |
| A5 timeout mata a árvore | `test_gate_run.py::test_timeout_kills_the_process_tree_within_the_limit`; `gates.py` `kill_tree` |
| A6 um só `human-approval`, revisão ausente dita | `test_validate_report_has_one_human_approval_and_names_the_missing_review`; código em `gates.py` (`results` sem o `human-approval` repetido; `independent-review` ausente vira `not-run` com "independent-review.md is missing") |
| A7 YAML de ida e volta | `test_yaml_roundtrip.py` (três testes, inclusive caso de impasse com `12e4567`); `common.py` `CoreDumper` |
| A8 impasse com sucesso repetido, `RESOLVED` recusa | `test_impasse_success.py` (dois testes, mais `test_frozen_impasse_attempt_exits_2`) |
| A9 `secrets scan` | `test_secrets_coverage.py`: arquivo grande, evidência de mudança, `--history` sem git |
| A10, A11, A12 adoção e descoberta | `test_adoption.py`: `test_stale_lists_what_entered_and_left`, `test_two_analyses_have_the_same_digest`, `test_apply_keeps_review_and_only_adds`, `test_discovery_follows_git`, `test_colliding_ids_name_both_paths`, `test_bad_manifest_is_an_unknown`, `test_utf16_manifest_is_an_unknown` |
| A13, A14 intake e init | `test_intake_init.py` (sete testes, inclusive `.gitignore` UTF-16 em `init` e em `claude enable` antes de gravar) |
| A15 contexto | `test_context_links.py`: links legítimos e quebrado com alvo, UNC, crase, CRLF/LF, resumo do gate |
| A16 Claude Code | `test_claude_enable.py`: `check` por conteúdo, hook do usuário preservado, `hooks` com forma estranha, `doctor` termina |
| A17 build e referência | `test_build_drops_files_removed_from_the_package`, `test_cli_reference_ignores_terminal_width_and_color`; gate `cli-docs` passou |
| A18 avaliador | `test_assessor_signals.py`: piso de `docs/security.md` L0, `CONSTITUTION.md` L3, `src/auth/login.py` L2, lista de revisores por cascata (L1 CRITICAL só `aifw-security`), `author` não é auth |
| A19 suíte e gates | 1780 passed (`tests.txt` e o gate `tests` desta rodada), ruff limpo, `validate` sem bloqueio exceto a linha `Resultado:` |

Os 26 cenários ligados na `traceability.yaml` têm `verifiedBy` para um arquivo de teste existente com status `passed`; ADR-0075 e o design aparecem como `governedBy` e `designedBy`.

### Traços fracos do `spec analyze`

- **SCN-AIFW-DISCOVERY-GIT (0,321): coberto.** `test_adoption.py::test_discovery_follows_git` monta o cenário literal: repositório git com um worktree real em `.claude/worktrees/wt1` (com `package.json` e um ADR), `dist/` ignorado pelo `.gitignore` com `package.json` dentro, e `package.json` mais `pyproject.toml` na raiz. Afirma `moduleManifests == ["package.json", "pyproject.toml"]`, `adrFiles == []` e um só Component (`component:sample-root`) com os dois manifests na descrição. O traço é fraco só porque o texto do cenário está em português e o do teste, em código; não falta cobertura.
- **SCN-CONTEXT-LINE-ENDINGS (0,397): coberto.** `test_context_links.py::test_crlf_and_lf_share_a_hash` grava o documento em CRLF (bytes), gera o snapshot com `build_index(write=True)`, regrava o mesmo texto em LF e exige `check_context` com `status == "pass"` e sem achados. É o `given/when/then` do cenário. A documentação (`docs/context-intelligence.md` e ADR-0075) cobre o efeito de uma só vez para quem já tem CRLF.

### Documentação contra o código

Conferi contra o código e não achei contradição: ADR-0075 (nove decisões, todas com correspondente no diff; `BLOCKED` em `specs.py`, `find_root` em `common.py`, `without_ours` e `hook_events` em `claude.py`, `scan_history` com `NOT_READY`, `project_files` em `discovery.py`); CHANGELOG (os itens batem com `cli.py`, `gates.py`, `impasse.py`, `secrets.py`, `context.py`); `docs/cli.md` e `HOW_TO_USE.md` (códigos de saída, lista de comandos sem projeto igual a `ROOTLESS`); `docs/claude-code.md` (os seis eventos da lista de desabilitar são os de `HOOKS`; `assess verdict` está em `APPROVALS`); `docs/quality-gates.md` (600 s é o padrão de `run_command`); `docs/spec-lifecycle.md`, `docs/existing-project-adoption.md`, `docs/impasse-prevention.md`, `docs/project-intake.md`, `docs/routing.md`, `docs/security.md`, `docs/windows-wsl.md` e as skills `aifw` e `aifw-workflow`. O CHANGELOG avisa da saída 2, dos arquivos órfãos em subpasta e do `DOCUMENT_CHANGED` único em CRLF.

### Eixo Standards (`code-review`, fontes de padrão do repositório)

Sem violação dura. Observações de juízo:

- `find_root` foi movido de `hooks.py` para `common.py` e importado, sem duplicar; `project_files` também saiu de `specs.py` para `discovery.py` com os chamadores ajustados. Sem código morto deixado (`MAX_BYTES` removido, `git_lines` fora do import de `specs.py`).
- `test_hooks.py` passou a contar `subprocess.Popen(` junto com `subprocess.run(` na checagem de chamadas de processo: coerente com a troca em `run_command`. O teste `test_store_python_alias_is_not_used_for_gates` ficou com a mesma asserção (troca de `run` por `Popen` no mock), sem enfraquecer.
- Os testes novos citam o cenário no comentário (`# SCN-...`) e seguem o estilo dos vizinhos; `ruff` limpo.
- Smell leve: `intake.parse_charter_value` repete o `require(field in EDITABLE_FIELDS)` que `set_charter_field` já faz (a primeira chamada vem antes, então a mensagem sai igual). Smell leve: `has_content` define `depth` dentro do `if section`. Nenhum dos dois pede correção.

### Ressalvas (não reprovam)

1. `design.md` (Approach, item 7) diz que o prefixo vira `auth(?!or)`; o código usa `auth(?!or(s|ing)?$)` em `assessment.py`, que é o correto (`auth(?!or)` tiraria também `authorization`). O teste `test_author_is_not_auth` cobre `authorization/policy.py` e `authorize.py` como sensíveis. ADR-0075 e docs já descrevem o comportamento do código; só o texto do design ficou para trás.
2. A19 diz "Windows e Linux", mas só rodei e só há evidência no Windows. O ramo POSIX de `kill_tree` (`os.killpg` com `start_new_session`) e o `test_gate_run.py` no Linux dependem da CI; as ressalvas do Security e do Adversário já registram o Linux como não verificado.
3. `OUR_COMMAND` também reconhece `aifw assess judge` (o juiz removido), o que a doc de "desabilitar" não cita; efeito só no `enable`, que limpa essa entrada antiga.
4. As ressalvas do Security e do Adversário acima seguem valendo e não são achados novos.

Nenhum critério sem evidência, nenhum gate falhando além da linha `Resultado:`, nenhum cenário sem teste, nenhuma doc contradizendo o código.

Resultado: aprovado com ressalvas
