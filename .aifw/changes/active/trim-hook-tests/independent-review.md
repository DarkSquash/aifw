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

Parte 1 sem a suíte; parte 2 depois do merge do PR 90, com as correções. Diff conferido contra `origin/main` (e40a9c7); o `main` local está atrasado (2ee4d0c). Desde a parte 1, o código do hook só mudou em comentários.

### Critérios de aceitação

| Critério (proposta) | Evidência |
| --- | --- |
| Fixture com o mesmo conteúdo | JSON de `legacy-parity.json` na `origin/main` e no `HEAD` comparado: igual (1.560 para 79 linhas). |
| Mesmo conjunto de comandos e decisões | Na parte 1, rodei os nove arquivos (`test_hook_acts`, `test_ask_only_what_matters`, `test_hook_protections`, `test_indirect_code`, `test_fewer_prompts`, `test_shell`, `test_hook_gaps`, `test_gh_writes`, `test_hooks`) nas duas versões com `-n 4`, registrando cada chamada a `evaluate` e `analyze`: 1.830 passam na `main` e 1.805 no branch. O que só existe na `main` é caso de `opaqueCode`, aviso de script alterado, variável, configuração do git ou `script-shell`, mais `git push --force` e `-fu origin feat/x`, cujo gêmeo está em `test_agent_autonomy.py` (fora dos nove). |
| Decisão igual à da `main` com a política padrão | `evidence/compare-main.md`, que registra a comparação refeita com o código final; nos comandos dos testes, a gravação acima não mostra outra diferença. |
| `opaqueCode` `ask`, `allow` ou sem a chave | `test_hooks.py::test_removed_options_are_accepted_and_ignored`. |
| Rede em código negada com `confidential`, `restricted` e `denied` | `test_ask_only_what_matters.py::test_network_in_code_and_localhost_keep_their_limits`. |
| `changeScope` `ask`, `allow`, `off` | `test_removed_options_are_accepted_and_ignored` (edição fora do plano e do `tasks.yaml`). |
| Script que não existe continua ilegível | `test_indirect_code.py::test_a_script_the_same_command_creates_is_opaque`. |
| Orquestração com `tasks.yaml` ilegível | `test_orchestration.py::test_a_broken_plan_keeps_the_orchestration`, `test_structure_leftovers.py::test_unreadable_tasks_keep_orchestration` (sessão negada, subagente livre). |
| Suíte, lint e gates | `aifw validate --change trim-hook-tests --write`: resultado abaixo. |

Os 18 repetidos (7 + 2 + 2 + 4 + 3) têm o gêmeo presente, com a mesma decisão esperada; o gêmeo de `Remove-Item -Recurse build` roda pela ferramenta PowerShell, e o caso que saiu rodava por Bash. Os quatro deploys novos (`terraform`, `kubectl`, `helm`, `gcloud`) estão em `test_hook_protections.py::test_6_deploys_ask`.

### Cenários da spec

- `SCN-AUTONOMY-APPROVED-SCOPE`, `SCN-AUTONOMY-EXTERNAL-WRITES`, `SCN-GRAPHIFY-HOOK-UNCHANGED` (`test_graphify_default.py::test_hook_lets_graphify_through`), `SCN-HOOK-BROKEN-PLAN`, `SCN-HOOK-UNREADABLE-CODE` (Perl, binário, script inexistente, `test_a_setting_on_the_line_does_not_hide_the_action`) e `SCN-HOOK-CODE-NETWORK`: cobertos.
- `SCN-HOOK-GIT-EXEC`: coberto por `test_indirect_code.py` (tipo `git-local`, negação em `.git/hooks` e `.git/config`) e, para o revisor, por `test_reviewer_guardrails.py` (`git config core.hooksPath x` negado; leituras livres).
- Deltas e specs atuais: os sete requisitos que ficaram falsos em `.aifw/specs/current/` estão nos deltas. O PR 90 não mudou o `REQ-GRAPHIFY-HOOK-UNCHANGED`, então o delta não apaga nada dele.

### Standards

Sem `CONTRIBUTING.md` nem `CODING_STANDARDS.md`; o padrão documentado é o `ruff` e o `AGENTS.md`. O diff é quase só remoção. Juízo: `if kind == "opaque": pass` em `hooks.py:244` é um ramo vazio mantido para a cadeia de `elif`; sem violação.

### Textos em vigor

Termos buscados no projeto, fora de `.aifw/changes/archive` e `.claude/`: `opaqueCode`, `changeScope`, `ilegível`, `opaco`, `opaque`, `cannot read`, `mesmo comando`, `script-shell`, as variáveis e chaves do git retiradas, `variáveis de ambiente`, `plano aprovado`, `paths do plano`, os nomes das funções removidas, `pede confirmação`, `eval` e os números dos ADRs alterados.

Os quatro defeitos da parte 1 (ADR-0019, 0030, 0077 e 0094 sem nota) estão resolvidos: cada um tem a nota no `Status` e está no "Altera" do ADR-0105. A renumeração de 0103 para 0105 está em todas as referências; as que seguem em 0103 são do ADR do graphify (PR 90). `CHANGELOG.md`, `docs/migrations.md`, `hook_control.py`, `tasks.yaml` e `compare-main.md` também foram corrigidos. Não achei outro texto em vigor falso.

### Ressalvas

- `.aifw/permissions.yaml:12`: o comentário não diz que `opaqueCode` é ignorada. Mantido de propósito (a chave fica até o hook instalado se atualizar, e o ADR e `docs/claude-code.md` já dizem que ela é ignorada).
- A comparação refeita com o código final está registrada em texto; não a repeti sobre o histórico.
- Seguem as ressalvas do adversário sobre `PAGER=x env -iS ''` e a redação do ADR-0105 na linha 31.

Resultado: aprovado com ressalvas
