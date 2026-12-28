# Revisão — update-idle-5min

Revisor único (L2 SAFE): eixos Spec, Standards e QA. Diff: `evidence/review.diff`.

## QA

### Critérios de aceitação

| Critério | Evidência |
| --- | --- |
| 1. Registro de 3 min não atualiza; de 7 atualiza | `tests_python/test_update_local.py::test_session_is_active_for_five_minutes` (3 e 7); `scripts/update-local.ps1:66` usa `AddMinutes(-5)` |
| 2. `aifw` instalado em execução: não atualiza nem avisa falha | `test_waits_while_the_installed_aifw_is_running` (sem uv, sem msg, sem notificação, commit não aplicado, log com "postponed"); `update-local.ps1:69-72` |
| 3. O uv recebe sempre a origem do GitHub | `test_applies_the_new_commit_once` e `test_install_registers_the_task_and_installs_from_github`; `update-local.ps1:40` e `:77` usam `$Source` |

### Cenários da spec

| Cenário | Evidência |
| --- | --- |
| SCN-LOCAL-UPDATE-APPLY | `test_applies_the_new_commit_once`, `test_copy_of_the_script_is_renewed_after_a_merge` |
| SCN-LOCAL-UPDATE-BUSY | `test_waits_while_a_worktree_session_is_recent` |
| SCN-LOCAL-UPDATE-RUNNING | `test_waits_while_the_installed_aifw_is_running` |
| SCN-LOCAL-UPDATE-SOURCE | `test_applies_the_new_commit_once` (argumento entregue ao uv, com dublê); a troca de origem no uv real está na ressalva 1 |

### Pontos pedidos

- Comparação de caminho no PowerShell 5.1 (5.1.26100.10248): `(Get-Command aifw).Source` devolve `C:\Users\DarkSquash\.local\bin\aifw.exe`. Com o `aifw` instalado em execução, `Get-Process` e `Win32_Process` mostram o mesmo caminho no processo `aifw.exe` (o pai; o `python.exe` do venv é filho), e a expressão do script casou. Numa primeira leitura, 300 ms depois de iniciar, o `Path` veio vazio; nas seguintes, com 100 ms e 500 ms, veio preenchido. O caso coberto, um `aifw validate` de minutos, não depende desse instante.
- `$Source`: definido em `update-local.ps1:15`, no escopo do script, antes dos usos nas linhas 40 e 77.
- O arquivo `.ps1` continua ASCII.

### Textos em vigor

Termos procurados no projeto: `uv tool upgrade`, `tool upgrade`, `15 min`, `15 minutos`, `15 minutes`, `AddMinutes(-15`, `quinze`, `update-local`, `ADR-0081`, `REQ-LOCAL-UPDATE`, `SCN-LOCAL-UPDATE`, `aifw-update`, `atualização automática`, `uv tool install`.

- `.aifw/specs/current/local-update.yaml:9,13,21` ainda diz 15 minutos: muda no arquivamento, pelo delta, que mantém os cenários atuais. Não é achado.
- `docs/decisions/ADR-0081-local-auto-update.md:14`: `uv tool upgrade` aparece como medida da sonda no contexto, e continua verdadeira. Os itens 2 e 3 e as consequências estão atualizados.
- `scripts/update-local.ps1:76`: cita `uv tool upgrade` para dizer por que não é usado.
- `docs/claude-code.md`, CHANGELOG (entradas não lançadas, com "Atenção ao atualizar") e testes estão atualizados. `README.md`, `HOW_TO_USE.md`, `docs/migrations.md` e as mensagens em `python/aifw` não falam do intervalo nem do comando da atualização automática.

### Eixo Spec

Nada faltando, parcial ou fora do pedido. O adiamento por `aifw` em execução está no Scope da proposta.

### Eixo Standards

Fontes: `AGENTS.md` e o cabeçalho do próprio script (PowerShell 5.1, ASCII); não há `CONTRIBUTING.md` nem `CODING_STANDARDS.md`. Nenhuma violação e nenhum smell a apontar.

### Ressalvas

1. O `uv tool install --upgrade git+...@main` sobre uma instalação vinda de pasta local não foi medido nesta revisão: o hook nega `uv tool install` e `git clone` ao revisor, e os testes usam um dublê do uv. A favor: `uv help tool install` (0.12.7) diz que `--upgrade` implica `--refresh`; a sonda registrada no ADR-0081 mediu a troca de diretório para git com `uv tool install` sem `--force`; a instalação atual deste PC está em `main` por git (`direct_url.json`, commit `04f93aab`), sem registro de qual comando a deixou assim. O mesmo comando com `aifw-hook.exe` em uso também não foi medido (a falha cai no aviso e na nova tentativa).
2. Um processo do `aifw` instalado que trave adia a atualização sem prazo, só com linha no log, sem aviso à pessoa. É hipótese, não observada.

### Validação

`aifw validate --change update-idle-5min`, uma vez, depois deste arquivo; o resultado fica no registro do próprio `validate`.

Resultado: aprovado com ressalvas
