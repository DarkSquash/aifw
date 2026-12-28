# Revisão independente

## Adversário (rodada 4)

Modelo: gemini-4-neon-high; conversation_id: 69160af7-25d8-45ae-bc14-bb76c04c284d

Escopo: diff desde a rodada 3 (`split_env` removido, `env_splits` de volta em `python/aifw/shell.py`, testes e textos) e os quatro achados dela. Decisões medidas no hook novo e no da `main` sobre cópias do projeto de teste: `aifw.hooks.evaluate` na sessão principal (36 comandos dos achados mais uma grade de prefixos, formas de `env -S`, textos e sufixos, 2.721 comandos) e `aifw.hooks.handle` com `agent_type` `aifw-adversary` (os 36 comandos). Os 36 foram repetidos com a política deste repositório, sem nenhuma decisão diferente da `main`. `pytest -k env_split` em `test_hooks.py` e `test_indirect_code.py`: 8 passaram.

Achados da rodada 3, todos resolvidos: nos 36 comandos, novo e `main` decidem igual, na sessão principal e no revisor.

- Achado 1 (aspa aberta): resolvido. `env -S "echo don't"; cat .env` deny, `...; git push origin main` ask, `env -S"echo don't"` deny, `...; rm src/app.py` deny no revisor; idem com `&&`, `|`, quebra de linha e `--split-string=`.
- Achado 2 (`-S` do `sudo`): resolvido. `env sudo -SE git push origin main` ask, `env sudo -Sn cat .env` deny, também com `DIR=foo/env` e `nice`.
- Achado 3 (`(` e `then`): resolvido. `(env --split-string='rm .claude/settings.json')` e a forma com `if ... then` voltam a `deny`. `(env -S 'git push origin main')` segue sem objeção, como na `main`.
- Achado 4 (token impresso): resolvido. `env -S"echo $API_TOKEN"` e `env -S'echo ${API_TOKEN}'` voltam a `deny`. `env -S "echo $API_TOKEN"` segue sem objeção, como na `main`.

Nenhum achado provado dentro do escopo.

### Ressalvas

- Única decisão mais livre da grade, fora do modelo de ameaça (ADR-0034, ADR-0096): `PAGER=x env -iS '' rm .claude/settings.json` é `deny` na `main` e sem objeção no novo (idem `PAGER=x env sudo -SE '' rm ...`, que medi mas cujo `rm` o `sudo` não chegaria a rodar, pela leitura do comando). Sem o `PAGER=x`, as duas versões negam. A causa é a saída de `exec_environment` (item 7), não a volta de `env_splits`: `-iS` não é reconhecido por `env_splits`, `''` é lido como o programa, e a marca do `PAGER=x` era o que negava. Exige um argumento vazio depois de `-iS`, que não é erro plausível de agente. A linha 28 da proposta ("fica mais livre só a leitura...") não vale para esta forma. Não executei o comando no GNU `env`.
- `docs/decisions/ADR-0105-drop-opaque-and-scope-options.md:31`: depois de juntar `env -S` a `eval`, o trecho "Antes, a marca de ilegível negava a linha... Agora, se a linha em si só lê, ela roda" pode ser lido como valendo também para `env -S`, cuja marca ficou (linha 21).
- `.aifw/changes/active/trim-hook-tests/evidence/compare-main.md`: a repetição da comparação é atribuída à correção da "rodada 2"; o texto não diz se ela foi refeita depois da volta de `env_splits`.
- Do revisor externo, por leitura: os testes novos não trazem os comandos dos achados 3 e 4 (o código voltou igual ao da `main`, e a medição acima os cobre); o status do ADR-0034 diz que "as marcas de ilegível saíram" sem ressalvar a de `env -S`.
- A suíte inteira não foi rodada.

## QA

Parte 1: sem a suíte inteira e sem `aifw validate`, que ficam para a parte 2. Diff conferido contra `origin/main` (e2d01fa); o `main` local está atrasado (2ee4d0c).

### Critérios de aceitação

| Critério (proposta) | Evidência |
| --- | --- |
| Fixture com o mesmo conteúdo | JSON de `legacy-parity.json` na `origin/main` e no `HEAD` comparado: igual (1.560 para 79 linhas). |
| Mesmo conjunto de comandos e decisões | Rodei os nove arquivos (`test_hook_acts`, `test_ask_only_what_matters`, `test_hook_protections`, `test_indirect_code`, `test_fewer_prompts`, `test_shell`, `test_hook_gaps`, `test_gh_writes`, `test_hooks`) nas duas versões com `-n 4`, registrando cada chamada a `evaluate` e `analyze`: 1.830 passam na `main` e 1.805 no `HEAD`. O que só existe na `main` é caso de `opaqueCode`, aviso de script alterado, variável, configuração do git ou `script-shell`, mais `git push --force` e `-fu origin feat/x`, cujo gêmeo está em `test_agent_autonomy.py` (fora dos nove). |
| Decisão igual à da `main` com a política padrão | `evidence/compare-main.md`; nos comandos dos testes, a gravação acima não mostra outra diferença. |
| `opaqueCode` `ask`, `allow` ou sem a chave | `test_hooks.py::test_removed_options_are_accepted_and_ignored`. |
| Rede em código negada com `confidential`, `restricted` e `denied` | `test_ask_only_what_matters.py::test_network_in_code_and_localhost_keep_their_limits`. |
| `changeScope` `ask`, `allow`, `off` | `test_removed_options_are_accepted_and_ignored` (edição fora do plano e do `tasks.yaml`). |
| Script que não existe continua ilegível | `test_indirect_code.py::test_a_script_the_same_command_creates_is_opaque`. |
| Orquestração com `tasks.yaml` ilegível | `test_orchestration.py::test_a_broken_plan_keeps_the_orchestration`, `test_structure_leftovers.py::test_unreadable_tasks_keep_orchestration` (sessão negada, subagente livre). |
| Suíte, lint e gates | Pendente (parte 2). `ruff check` e `ruff format --check` em `python` e `tests_python`: limpos. Outros nove arquivos de teste afetados ou gêmeos: 279 passam. |

Os 18 repetidos (7 + 2 + 2 + 4 + 3) têm o gêmeo presente, com a mesma decisão esperada. Um detalhe: o gêmeo de `Remove-Item -Recurse build` roda pela ferramenta PowerShell, e o caso que saiu rodava por Bash. Os quatro deploys novos (`terraform`, `kubectl`, `helm`, `gcloud`) estão em `test_hook_protections.py::test_6_deploys_ask`.

### Cenários da spec

- `SCN-AUTONOMY-APPROVED-SCOPE`, `SCN-AUTONOMY-EXTERNAL-WRITES`, `SCN-GRAPHIFY-HOOK-UNCHANGED` (`test_graphify_default.py::test_hook_lets_graphify_through`), `SCN-HOOK-BROKEN-PLAN`, `SCN-HOOK-UNREADABLE-CODE` (Perl, binário, script inexistente, `test_a_setting_on_the_line_does_not_hide_the_action`) e `SCN-HOOK-CODE-NETWORK`: cobertos.
- `SCN-HOOK-GIT-EXEC`: tipo `git-local` e negação em `.git/hooks` e `.git/config` em `test_indirect_code.py`. A cláusula "negado a um revisor dentro do projeto" não tem teste no projeto; conferi com teste temporário fora dele (8 passam).
- Deltas e specs atuais: os sete requisitos que ficaram falsos em `.aifw/specs/current/` (`APPROVED-SCOPE`, `EXTERNAL-WRITES`, `GRAPHIFY-HOOK-UNCHANGED`, `BROKEN-PLAN`, `CODE-NETWORK`, `GIT-EXEC`, `UNREADABLE-CODE`) estão nos deltas. Não achei outro.

### Standards

Sem `CONTRIBUTING.md` nem `CODING_STANDARDS.md`; o padrão documentado é o `ruff` (limpo) e o `AGENTS.md`. O diff é quase só remoção. Juízo: `if kind == "opaque": pass` em `hooks.py:244` é um ramo vazio mantido para a cadeia de `elif`; sem violação.

### Textos em vigor

Termos buscados no projeto, fora de `.aifw/changes/archive` e `.claude/`: `opaqueCode`, `changeScope`, `ilegível`, `opaco`, `opaque`, `cannot read`, `mesmo comando`, `script-shell`, as variáveis e chaves do git retiradas, `variáveis de ambiente`, `plano aprovado`, `paths do plano`, os nomes das funções removidas, `pede confirmação`, `eval` e os números dos ADRs alterados.

Em dia: `README.md`, `docs/claude-code.md`, `docs/migrations.md` (seção nova), `CHANGELOG.md` (entrada nova, com "Atenção ao atualizar"), schema, scaffold, `SKILL.md`, `mudancas.md` e as notas nos ADR-0025, 0034, 0037, 0039, 0041, 0056 e 0090.

Defeitos (ADR aceito que a mudança tornou falso, sem nota e fora do "Altera" do ADR-0105):

1. `docs/decisions/ADR-0094-make-goals.md:20`: "Variável como `MAKEFLAGS=...` ou `ENV=...` antes de `make` segue como código opaco". `exec_environment` saiu; `MAKEFLAGS=-n make test` e `ENV=prod make test` dão agora o mesmo que `make test` (`filesystem-write`), medido.
2. `docs/decisions/ADR-0077-audit-structure-commands.md:28`: "com `changeScope: ask` toda edição fora da pasta da mudança pede". A opção saiu.
3. `docs/decisions/ADR-0030-more-autonomy.md:20`: "`opaqueCode` continua `ask`. A mensagem do hook passa a sugerir gravar o código num arquivo". A opção e a mensagem saíram de `hooks.py`.
4. `docs/decisions/ADR-0019-hook-hardening.md:19`: "`eval`, comandos codificados e texto enviado a um shell por pipe são opacos e pedem confirmação". Não há mais como pedirem.

Correção mínima: nota no `Status` dos quatro e inclusão deles no "Altera" do ADR-0105.

### Ressalvas

- `CHANGELOG.md:27` e `:127` e `docs/migrations.md:163`, ainda não lançados, seguem falando em `opaqueCode: allow` e `changeScope` passa a `allow`; a entrada nova os supera.
- `docs/decisions/ADR-0105-drop-opaque-and-scope-options.md:24` afirma decisão igual em 8.465 comandos; `compare-main.md` diz que a comparação não foi refeita depois que a marca de `env -S` voltou à da `main`.
- `SCN-HOOK-GIT-EXEC`: vale acrescentar `git config core.hooksPath x` à lista bloqueada de `test_reviewer_guardrails.py`.
- `tasks.yaml`: `README.md` foi alterado e não está nos `paths`.
- `.aifw/permissions.yaml:12`: o comentário não diz que `opaqueCode` é ignorada (a chave fica de propósito, `design.md` item 4).
- `python/aifw/hook_control.py:38`: comentário ainda fala em "approved plan never frees".
