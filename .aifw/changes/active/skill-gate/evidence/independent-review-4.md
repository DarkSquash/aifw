# Revisão independente — skill-gate

Modelo externo dos revisores Security e Adversário: gemini-4-neon-high (Antigravity CLI). Rodadas anteriores em `evidence/independent-review-1.md`, `-2.md` e `-3.md`.

## Security

Aprovado na rodada 2 (conversa 2bc0d61f-dd0f-4c4d-b1f9-e8de7d2564ed): S1 e as ressalvas da rodada 1 fechados, nenhum achado provado.

Ressalvas de borda, aceitas: relógio atrasado adia a liberação da terceira tentativa; se apagar o temporário também falhar, a exceção escapa; um hook do usuário que comece por `aifw-skills ` é tratado como do AIFW.

## Adversário

Rodada 4 (conversa c8d1fecf-9395-40d3-b7be-75d7e007ff9a), sobre `evidence/round4.diff`: nenhum achado provado. O achado da rodada 3 foi fechado, e a comparação com as versões anteriores, em 65 formas de cada comando, não mostrou perda de cobrança.

Ressalvas:

1. Os ramos novos da regra de texto não tinham teste próprio: dois casos acrescentados depois desta rodada.
2. Caminho entre aspas numa linha que o leitor não entende não é cobrado, como antes.
3. `$r += gh pr create`, `[string]$u = gh pr create` e `return gh pr create` não são cobrados no PowerShell, como antes.

## QA

### Achado que reprova

**ADR-0016, aceito e não revisto, ficou falso.** `docs/decisions/ADR-0016-per-project-activation.md`:

- linha 14, decisão 1: "`aifw claude install` instala só o comando `/aifw` em `~/.claude/skills/aifw/`";
- linha 21, consequência: "Projetos sem AIFW não carregam skill nem hook";
- linha 17, decisão 4 (ligada às duas): "O hook global ... deixam de existir".

O que contradiz: `install_command` em `python/aifw/claude.py` também cria `~/.claude/skill-packs.yaml` e registra o hook `aifw-skills` em `~/.claude/settings.json`, que roda em todo projeto (ADR-0100, `HOW_TO_USE.md` "Skills obrigatórias", `docs/claude-code.md` linha 3). O status do ADR-0016 é só `accepted`, e o ADR-0100 não traz `Amends`.

Correção: marcar no status do ADR-0016 os pontos emendados pelo ADR-0100 e acrescentar `Amends: ADR-0016` ao ADR-0100.

### Critérios de aceitação

| # | Critério | Evidência | Situação |
| --- | --- | --- | --- |
| 1 | Edição sem as skills é negada com os nomes; depois passa | `tests_python/test_skill_gate.py`: `test_file_is_denied_until_the_pack_skills_are_loaded`, `test_skills_loaded_by_the_session_do_not_count_for_a_subagent` | coberto |
| 2 | Delegar sem `Skills:` é negado; o subagente carrega antes de editar | `test_delegation_needs_the_skills_line`, `test_subagent_loads_the_skills_its_brief_names` | coberto |
| 3 | Skill não instalada não é exigida e é avisada | `test_missing_skill_is_not_required_and_is_announced` | coberto |
| 4 | Depois de duas negações iguais, libera e registra | `test_third_attempt_is_released_and_recorded`, `test_denials_in_the_same_burst_count_once` | coberto |
| 5 | Erro, tabela ausente ou inválida libera e avisa | `test_bad_or_disabled_table_never_denies`, `test_missing_table_is_announced_and_a_disabled_one_is_not`, `test_hook_error_is_shown_and_releases` | coberto; o aviso de tabela inválida não tem teste (ressalva 3) |
| 6 | `claude install` não duplica nem apaga hooks, não sobrescreve a tabela | `test_install_is_idempotent_and_keeps_what_is_the_users`, `test_disabled_table_removes_only_our_hooks`, `test_install_leaves_unreadable_files_alone`, `test_install_keeps_a_users_hook_with_a_similar_name`, `test_failed_write_keeps_the_settings_and_leaves_no_temp_file` | coberto |

Cenários da spec: FILE, COMMAND (`test_command_is_denied_without_its_skill`), BRIEF, OPEN, INSTALL e OFF estão cobertos pelos testes acima, no gate `tests`.

### Validação e gates

`PYTEST_XDIST_AUTO_NUM_WORKERS=5 uv run --no-sync aifw validate --change skill-gate --write --json`, uma vez: `status: pass`, sem bloqueios nem avisos (2026-12-28T03:09:19Z). Passaram `build`, `cli-docs`, `context-integrity`, `independent-review`, `lint`, `manifest`, `project-map`, `secret-scan`, `session-conformance`, `tests` e `typecheck`. Registro em `evidence/validation.json`; `evidence/validate.txt` não foi gravado, porque o revisor não escreve fora deste arquivo.

Ordem usada: a validação rodou com um `Resultado: aprovado com ressalvas` provisório. Com o resultado final abaixo, o `independent-review` passa a falhar e o `validation.json` fica desatualizado: rodar `validate` de novo depois da correção.

`Mapa:` não se aplica (não há `docs/project-blueprint.md`).

### Textos em vigor

Procurados nos arquivos versionados, fora de `changes/`: `grill-me`, `design-mobile-apps`, `setup-pre-commit`, `git-guardrails`, `to-spec`, `to-tickets`, `triage`, `research`, `executing-plans`, `subagent-driven`, demais skills do superpowers; `claude install`, `claude check`; `aifw.yaml`, "nada roda", "em qualquer projeto", `settings.json`; "por projeto", "desligado", "hook global", "não carregam", "instala só".

- Falso: ADR-0016 (acima).
- Atualizados pela mudança: `docs/claude-code.md`, `HOW_TO_USE.md`, `README.md`, `docs/cli.md`, `docs/project-intake.md`, referência de CLI e `CHANGELOG.md` (com "Atenção ao atualizar").
- `grill-me` resta em `docs/decisions/ADR-0013-skill-delegation.md` linha 20 como alternativa (ressalva 4). `executing-plans` e `subagent-driven-development` restam só para mandar ignorá-los.
- `.aifw/specs/current/aifw-control-plane.yaml` linha 80 e as demais ocorrências continuam verdadeiras ou são histórico.

### Standards

Fontes: `AGENTS.md`, `CONSTITUTION.md` e o `ruff` do gate `lint`; não há `CONTRIBUTING.md` nem `CODING_STANDARDS.md`. Nenhuma violação dura. Juízo, sem reprovar:

- possível Mysterious Name: "skills obrigatórias" nomeia duas coisas, os `REQUIRED_SKILLS` que o `claude check` cobra (`docs/claude-code.md` linha 87) e os pacotes `required` do hook (`HOW_TO_USE.md`);
- `scripts/skill_usage.py` lê `read_only_agents` do template, não da tabela editada pela pessoa.

### Ressalvas do QA

1. O hook não foi testado numa sessão real do Claude Code (o hook do projeto impede abrir outra sessão); fica para depois do merge. Os testes usam payloads e transcrições montados: o filtro `if`, o `agent_id` e o formato da transcrição não têm prova real.
2. O `design.md` pede medir a latência antes do PR; não há medição registrada.
3. Aviso de tabela inválida sem teste. Conferido à mão com `handle` e uma tabela quebrada no scratchpad: avisa no `SessionStart` e no stderr, e o `PreToolUse` libera. Durante a sessão o aviso só vai ao stderr.
4. ADR-0013, decisão 2, ainda cita `grill-me` como alternativa; vale anotar junto com a correção do ADR-0016.
5. `evidence/tests.txt` é de uma execução anterior, com 4 falhas; o resultado atual é o do gate `tests`. Atualizar ou remover.

Resultado: reprovado
