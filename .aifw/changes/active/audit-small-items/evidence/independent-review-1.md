# Revisão independente — Ajustes pequenos da auditoria

Seções devolvidas pelos revisores na resposta e gravadas aqui pela sessão, resumidas sem mudar a conclusão. Diff revisado: commit inicial da branch `claude/audit-small-items` contra `origin/main`.

## Security

Modelo: gemini-4-neon-high; conversation_id: 21bdaa17-44ff-43d2-9102-0498c587e79c

Achados de segurança provados: nenhum. O diff não altera `hooks.py`, `hook_control.py`, `hook_roles.py`, `shell.py`, `indirect.py` nem `permissions.yaml`, e não traz dependência ou segredo novo. Nenhuma frase de não aprovação passa a aprovar; `project_path(..., file=True)` recusa `..`, pasta, arquivo ausente e destino fora do projeto.

Ressalvas, lidas no código e não reproduzidas (o hook negou o script do revisor):

1. `common.py`: no Windows, com a trava presa por mais de cerca de 1 s, a leitura com `number` deve falhar com `PermissionError`; a docstring e o ADR-0095 diziam que grava mesmo assim.
2. `specs.py`, anterior à mudança: backtracking exponencial com "pode sim " repetido e "não" no fim; exige que a própria pessoa mande o texto.
3. `common.py`, anterior: `"id": null` ou texto no log causa `TypeError`.
4. `common.py`, anterior: linha truncada sem quebra no fim do log faz o registro seguinte se perder.
5. `cli.py`, anterior: a evidência é gravada como foi digitada, inclusive caminho absoluto.
6. `hook_session.py`: `runs show --session ""` vale como sessão omitida.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 009cfb01-d5d1-4511-b8c6-8547a10f22cb

Nenhum achado reprova a mudança. Conferido por sonda só de leitura: exemplos do critério 1, adoção do aifw `current` com `added` e `removed` (critério 4) e `runs show` com sessão inexistente.

Ressalvas: `runs show --session ""` não falha (reproduzido); texto do ADR-0095 impreciso no Windows sem a trava; evidência gravada como digitada; dois polegares seguidos sem espaço não aprovam (reproduzido); `id` não inteiro no log gera `TypeError`, como antes.

## Tratamento das ressalvas

Corrigidas depois da revisão: `runs show --session ""`, o texto da trava e o limite dos emojis colados. As demais são anteriores à mudança ou raras e ficam como estão.

## QA

Diff conferido: `368f18e..6efadc0` (inclui o commit das ressalvas).

### Verificação

`uv run aifw validate --change audit-small-items`, uma vez, no código da branch: `manifest`, `project-map`, `context-integrity`, `typecheck`, `lint`, `tests`, `build`, `secret-scan`, `session-conformance` e `cli-docs` passaram; `missingArtifacts` vazio, sem avisos. Saída 2 pelo único bloqueio `independent-review` (faltava a linha `Resultado:`). Sem `--write`. A saída não foi copiada para `evidence/`: o revisor só grava este arquivo.

### Critérios de aceitação

| # | Evidência | Situação |
|---|---|---|
| 1 | `tests_python/test_audit_small_items.py::test_natural_approvals` e `::test_natural_replies_that_do_not_approve` cobrem as frases do critério | coberto |
| 2 | `::test_l2_without_approval_warns_and_still_archives`, `::test_l2_with_approval_has_no_warning`; L3 bloqueia em `test_spec_validation.py` (`test_validate_report_has_one_human_approval_and_names_the_missing_review`) e `test_spec_integrity.py::test_archive_rechecks_l3_approval` | coberto |
| 3 | `::test_approved_adoption_stays_current` (current, `added`, `removed`, `invalid` com catálogo mudado); não aprovada continua `stale` em `test_adoption.py::test_stale_lists_what_entered_and_left` | coberto |
| 4 | `aifw adopt status` e `intake status` rodados nesta revisão: `brownfield-mapping` `current`; o diff não toca `PROJECT_MAP.md` e o gate `project-map` passou | coberto |
| 5 | `::test_impasse_evidence_must_be_project_files` (attempt e revalidate, caso intacto) e `::test_runs_show_of_a_missing_session_fails` (`latest` sem registros sai 0) | coberto |
| 6 | `::test_simultaneous_assessments_get_distinct_ids` (10 rodadas de 12) | coberto |

`evidence/before-fix.txt`: 16 falhas e 10 aprovados antes da correção.

Cenários dos deltas: todos têm teste que passa. `SCN-AUTONOMY-APPROVAL-TERMINAL` e `-WHOLE-REPLY` são cobertos por `tests_python/test_chat_approval.py`, e `SCN-AIFW-ADOPT-STALE` por `tests_python/test_adoption.py`.

### Textos em vigor

Procurados no projeto (fora de `changes/`, `runs/`, builds): `stale`, `venc`, `desatualiz`, `adopt status`, `adopt analyze`, `brownfield-mapping`; `pode seguir`, `pode prosseguir`, `bora`, `manda ver`, `palavra de aprova`, `👍`; `human-approval`, `assert_approval`, `L2/L3`, "aprovação ... L2"; `impasse attempt`, `revalidate`, `--evidence`, `runs show`, `--session`, `append_jsonl`, `read_lines`, "id repetido", "maior id"; `ADR-0075`.

Dois textos em vigor ficaram falsos (reprovam):

1. `docs/decisions/ADR-0075-audit-cli-specs-adoption.md:22`, ADR aceito e sem emenda: "`adopt status` compara a descoberta salva com uma nova e mostra `stale` com o que entrou e saiu." Contradiz `python/aifw/brownfield.py` (`assess_adoption`: adoção aprovada com fatos novos sai `current`), confirmado pelo `adopt status` desta revisão. O ADR-0095 declara emenda só ao ADR-0074. Correção: linha "Emenda" no ADR-0075 e ADR-0075 no cabeçalho do ADR-0095.
2. `CHANGELOG.md:67`, entrada ainda não lançada: "`adopt status` mostra `stale` (com `added` e `removed`) quando o repositório mudou depois da descoberta salva". Para adoção aprovada é falso, e contradiz a entrada do ADR-0095 na mesma seção "Não lançado". Correção: restringir a "antes da aprovação" (e citar a emenda do ADR-0075 na entrada nova).

Conferidos e corretos: `HOW_TO_USE.md`, `docs/existing-project-adoption.md` (inclusive a última frase sobre reexecutar `analyze`, pois `write_analysis` continua descartando a aprovação), `docs/migrations.md`, `docs/quality-gates.md`, `docs/claude-code.md`, `docs/impasse-prevention.md`, skills e agentes em `templates/`, `ADR-0074` (emenda cobre o item 2 e o limite do id repetido), `CHANGELOG` com "Atenção ao atualizar". `.aifw/specs/current/aifw-control-plane.yaml:20` ainda diz `stale`; o delta o modifica e entra no archive.

### Standards

Sem violação de padrão documentado (`AGENTS.md`, `CONSTITUTION.md`: spec, desenho, rollback e ADR presentes). Smells, só juízo:

- `python/aifw/assessment.py:20`: import de produção mantido só para os testes (`noqa`); eles poderiam usar `common.read_jsonl`.

### Ressalvas

- `traceability.yaml` liga `SCN-AUTONOMY-APPROVAL-TERMINAL`, `SCN-AUTONOMY-APPROVAL-WHOLE-REPLY` e `SCN-AIFW-ADOPT-STALE` a `TEST-SMALL`, que não os testa; os testes reais são os citados acima.

Resultado: reprovado
