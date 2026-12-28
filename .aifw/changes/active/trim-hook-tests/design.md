# Design — Cortes nos testes do hook e em duas opções sem uso

## Context

Desde 24/12 os testes cresceram de 12.596 para 15.140 linhas, e o Python sem testes, de 8.648 para 9.832. O levantamento da PRAC-67 mediu cada corte numa cópia separada. `changeScope` vem desligada desde o ADR-0056. O aviso de script alterado só devolve `opaque`, que `opaqueCode: allow` (o padrão dos projetos novos) deixa rodar.

## Approach

1. **Testes.** Reescrever a fixture; juntar as tabelas de mesma verificação em cada arquivo; tirar os 18 repetidos e as cópias de `pre`. Conferir com `pytest --collect-only` antes e depois.
2. **`changeScope`.** Tirar `outside_plan`, `widens_plan` e o parâmetro `scope` de `control_target`, e as chamadas em `hooks.py`. Ficam `edited_file` e `in_paths`, usadas pela orquestração, e `approved_plans` vira `approved_changes`, que só devolve os ids das mudanças aprovadas. No schema, a chave vira "Ignorado", sem restrição de valor, como `breakGlass`.
3. **Aviso de script alterado.** Tirar `rewritten`, `files_run`, `harmless_writer` e `basename` de `indirect.py`, e o que só os alimentava em `reading_requests`.
4. **`opaqueCode`.** Em `item_findings`, `opaque` nunca gera pedido, e o nome de rede em código deixa de depender da chave. Saem de `shell.py` `EXEC_ENVIRONMENT`, `exec_environment`, `harmless_setting`, `env_splits`, `EXEC_CONFIG` e a leitura das chaves de `git config`; sai de `indirect.py` `script_shell`. No lugar de `env_splits`, `split_env` lê o texto de `env -S` como o próprio comando. O tipo `opaque` continua, porque o impasse e os revisores o usam. `-c` do git num push continua pedindo (`protected`). No schema, a chave vira "Ignorado"; ela sai do scaffold. No `permissions.yaml` deste repositório ela fica por enquanto: o hook instalado no PC só se atualiza com as sessões ociosas, e sem a chave a versão antiga voltaria a pedir.
5. **Testes das opções.** Sai `test_approved_scope.py`; `add_change` e os casos de caminho (`./`, `\`, pasta e padrão) passam para `test_orchestration.py`. Saem os casos do mesmo comando em `test_indirect_code.py`, menos os de arquivo de script que não existe; o de `python -m` com módulo criado no mesmo comando sai, porque só o aviso removido o marcava.
6. **Textos.** ADR-0103, `docs/claude-code.md`, `mudancas.md` da skill, CHANGELOG e as notas nos ADR-0025, 0034, 0037, 0039, 0041, 0056 e 0090.
7. **Comparação com a `main`.** Rodar as duas versões do hook sobre os comandos do histórico, os que ele barrou e os dos testes, e guardar o resultado em `evidence/`.

Casos repetidos que saem e onde o gêmeo fica:

- De `test_deleting_files_runs` para `test_only_deleting_the_project_and_forced_pushes_ask`: `rm aifw.yaml`, `git rm .claude/skills/aifw-workflow/SKILL.md`, `rm .claude/agents/aifw-qa.md`, `rm docs/x.md`, `Remove-Item -Recurse build`, `git clean -fd`, `git reset --hard`.
- De `test_a_package_runner_does_not_hide_what_it_runs` para `test_6_deploys_ask`: `wrangler deploy`, `npx wrangler deploy`.
- De `test_other_forced_pushes_ask` para `test_work_branches_push_on_their_own`: `git push --force origin feat/x`, `git push -fu origin feat/x`.
- De `test_hook_gaps.py` para `test_gh_writes.py`: `gh -h`, `gh pr merge -h`, `gh gist create --help`, `gh copilot suggest x`.
- Repetidos no mesmo arquivo, fica um: `rm -rf *`, `uvx 'twine >= 5' upload x`, `gh pr merge --help`.

## Decisions

- Um PR só, com commits separados para os testes e para as opções.
- A chave `changeScope` continua aceita para não quebrar o `permissions.yaml` de quem já a escreveu.
- Os testes ficam nos mesmos arquivos, para não atrapalhar a escolha de testes por arquivo, em estudo em outra conversa.

## Risks and rollback

- Um comando escrito dentro de uma configuração do git, de uma variável ou de `script-shell` não é visto. Quando a linha em si só lê, ela deixa de ser negada por citar o núcleo fixo no valor e de pedir durante um impasse aberto.
- Quem usa `changeScope: ask` deixa de receber a confirmação, sem erro. O CHANGELOG avisa.
- Não há mais como pedir confirmação para código que o hook não lê; a pessoa decidiu assim em 28/12. O que o hook consegue ler nesse código (push, publicação, segredo) segue pela própria regra.
- Um script existente alterado e executado no mesmo comando é julgado pelo conteúdo antigo.
- Juntar tabelas pode perder um caso: a contagem e a comparação do conjunto de comandos cobrem isso.
- Outras conversas mexem em `hooks.py`: antes do PR, merge da `main`.
- Rollback: reverter o PR. Não há dado nem configuração a migrar.
