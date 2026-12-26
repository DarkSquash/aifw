# Revisão independente

Rodadas anteriores: `evidence/independent-review-1.md` a `evidence/independent-review-4.md`. A segurança (`aifw-security`) não teve achados na rodada 2. O usuário autorizou a rodada 5 depois da quarta reprovação do adversário.

## Adversário (rodada 5)

Condensado da seção devolvida pelo adversário. Escopo: diff de 54b13b8 a aa0b4e0 em `python/aifw/shell.py` (`make_goal_kinds`) e `tests_python/test_indirect_code.py`.

- Os dois achados da rodada 4 estão fechados: 87 testes de `make` passaram, com os comandos citados na rodada 4 pedindo confirmação.
- Nenhum caso plausível em que o ramo novo esconda um alvo, conferido por leitura do código; o hook negou os scripts próprios do revisor.
- Os testes novos provam o que o nome diz.
- Ressalvas sem prova: `make -j$(nproc) -C -f deploy`, com uma pasta chamada `-f`, esconderia o alvo (artificial, não executado); falta teste com redirecionamento logo depois de `$(...)`, que o código trata antes do ramo novo.

Achados: nenhum.

## QA

Base: diff contra `origin/main` (19b8b73). Eixo Standards (o Spec foi do adversário). Testes citados em `tests_python/test_indirect_code.py`; a execução da suíte é o gate `tests` do `aifw validate --change hook-make-allow`, que registra o próprio resultado.

### Critérios de aceitação

1. `make`, `make test`, `make build`, `make -C sub all` sem pedir, com qualquer Makefile: `test_make_runs_without_asking` (o Makefile do `make_project` faz `git push`).
2. Nomes de publicação e deploy pedem, também por script e `npm run`: `test_make_publishing_and_deploy_goals_ask`, `test_make_goal_kinds`, `test_make_goal_words_need_limits`, `test_make_deploy_and_publish_add_up`, `test_make_goals_around_redirects_options_and_variables_ask`, `test_make_in_a_confidential_project`.
3. Valor de opção ou variável não é alvo, com o limite de `$(...)`: `test_make_redirects_and_option_values_are_not_goals`, `test_make_substitution_as_option_value_does_not_ask`; o limite em `test_make_path_left_by_a_substitution_counts_as_a_goal` e `test_make_hyphen_rest_after_a_substitution_asks`.
4. Comparação com a `main`: `evidence/compare-main.txt` (6083 comandos; fora de `make`/`assess verdict`: 0), regravado no commit aa0b4e0, o último que mudou o código.
5. Outros scripts com a mesma decisão: os casos de `package.json`, scripts, módulos e git que ficaram em `test_indirect_code.py` (dos vetores saíram só os de `make`), mais o "fora: 0" do item 4.

Cenários do delta: `SCN-HOOK-MAKE-ASKS` e `SCN-HOOK-MAKE-RUNS` pelos testes dos itens 1 a 3; `SCN-HOOK-TASK-RUNNERS` por `test_package_scripts_include_pre_and_post_scripts` e os vetores com `npm test`.

### Decisão e textos

- ADR-0094 confere com o código (`make_goal_kinds`: opções curtas e longas, redirecionamento, dois tipos, limite do `$(...)`); ADR-0034 aponta a emenda no status.
- CHANGELOG em "Não lançado" com "Atenção ao atualizar"; `docs/claude-code.md` e `README.md` atualizados.
- Termos procurados: `makefile`, `make`, `gmake`, `mingw32`, `receita`, `recipe`, `pré-requisito`, `assess verdict`, `record_verdicts`, `código indireto`, `que o comando executa`, `MAKE_*`, `make_requests`, `make_commands`, `make_options`, `built_by_function`, `SHELL=`, `--eval`. Onde: projeto todo, incluindo README, HOW_TO_USE, docs, templates, specs vigentes, permissions, PROJECT_MAP, catálogo, comentários em `python/`, CHANGELOG não lançado e ADRs.
- Achado: `.aifw/specs/current/claude-hook.yaml:448-454` (receitas do Makefile) é o `REQ-HOOK-TASK-RUNNERS` que o delta modifica; o archive atualiza. `make test` como verificação (mesma spec, ADR-0089, CHANGELOG) continua verdadeiro. As menções a `assess verdict` em ADRs são histórico ou revistas pelo ADR-0088; na spec `task-assessor` e no CHANGELOG continuam verdadeiras. Nenhum texto em vigor ficou falso.
- Código morto: nenhum símbolo do leitor de Makefile resta em `python/` nem em `tests_python/`; o que sobrou em `indirect.py` tem uso.
- `PROJECT_MAP.md` e `.aifw/catalog.yaml` não citam ADRs nem os símbolos removidos; a coerência fica com os gates `project-map` e `context-integrity`.

### Standards

Sem violação de padrão documentado (`CONSTITUTION.md`, `AGENTS.md`; lint e formato ficam com os gates).

Ressalvas (juízo):

- O script que gerou `evidence/compare-main.txt` não está na pasta; a comparação não se reproduz só pelo arquivo.
- `R2_PATHS`, em `test_indirect_code.py`, leva o nome da rodada de revisão, não do que contém (smell Mysterious Name).

Resultado: aprovado com ressalvas
