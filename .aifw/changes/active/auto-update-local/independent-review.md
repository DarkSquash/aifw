# Revisão independente: auto-update-local

## Security

Aprovada sem achado provado na rodada 1, ver `evidence/independent-review-1.md`; as ressalvas 2 e 3 foram corrigidas (`scripts/update-local.ps1:35` recusa worktree e `:99` só renova a cópia se o script for igual ao da `origin/main`).

## Adversário

Modelo: Claude (fallback); conversation_id: nenhum (o `agy` não respondeu na rodada 1).

Rodada 2, eixo Spec, só a diferença desde a rodada 1 (`evidence/independent-review-1.md`): `--no-overwrite-ignore`, `-LiteralPath`, `$Root` absoluto sem barra final, testes novos e textos do ADR-0081, do design e de `docs/claude-code.md`. Os cenários rodaram no Windows PowerShell 5.1 com repositórios temporários e dublês; nada foi instalado nem registrado de verdade.

Nenhum achado provado.

### Achados da rodada 1

1. Arquivo local ignorado apagado pelo merge: fechado. No mesmo cenário, duas execuções saem com 1, o texto local fica intacto, o commit não é marcado e há um aviso só. Com o arquivo tirado do caminho, a rodada seguinte completa.
2. Sessão ativa não vista com colchetes no caminho: fechado. Com a pasta `proj [x]` e a worktree `w [1]` com registro de 1 minuto, o `uv` não é chamado e nada muda. Com o registro antigo, a rodada atualiza, avança, roda o `enable` na pasta certa e marca o commit.

### Regressões procuradas

- Arquivos ignorados ao lado dos versionados (`__pycache__`, `*.log`, `.claude/agents/`) não fazem o merge recusar, nem quando o commit apaga a pasta versionada; os arquivos locais ficam.
- `-Install` com `-Root .`, com barra no fim e com barras `/` registra o caminho absoluto limpo. A linha registrada, lançada de `System32` pelo `conhost`, aplica o commit. Isso fecha a ressalva 1 da rodada 1.
- Os textos do ADR, do design e dos docs trazem o comando de merge novo, e o ADR explica a recusa.

### Ressalvas

1. `GetFullPath` usa a pasta em que o PowerShell foi aberto, não a do `cd`. Numa sessão aberta em outra pasta, `-Install -Root .` depois do `cd` é recusado com "has no .git folder", sem instalar nem registrar. Só registraria a pasta errada se a pasta inicial também fosse um repositório. O comando documentado não passa `-Root`.
2. `-Root "C:\pasta\"` passado a `powershell -File` chega com uma aspa sobrando e o `GetFullPath` dá erro. Reproduzido na execução normal: o fetch falha, nada muda. A tarefa registrada não passa por isso, porque o caminho dela já está limpo.
3. Continuam as ressalvas 2 a 6 da rodada 1; a 2 (o `enable` altera arquivos versionados) agora está no ADR-0081.

## QA

Eixos: Standards e Spec (revisor único na segunda etapa). Lidos por inteiro: `scripts/update-local.ps1`, `tests_python/test_update_local.py`, proposta, spec, design, tasks, traceability, evidências, ADR-0081, a seção nova de `docs/claude-code.md` e o CHANGELOG. O script não foi executado fora dos testes, sem `-Install`, sem tarefa agendada e sem mexer na instalação real.

### Critérios de aceitação

| # | Critério | Evidência |
|---|----------|-----------|
| 1 | Main nova, sessões paradas: atualiza a instalação, avança a pasta e roda o `enable` | `test_applies_the_new_commit_once` (uv `tool upgrade aifw-cli`, `aifw claude enable` na pasta certa, arquivo avançado, `applied` = commit, segunda rodada sem chamadas). Script `:69-80`, `:96`. |
| 2 | Sem commit novo, nada é instalado | mesma segunda rodada de `test_applies_the_new_commit_once` (1 chamada de uv e 1 de aifw no total); script `:61`. |
| 3 | Registro de sessão com menos de 15 min na pasta principal ou numa worktree: nada muda e tenta de novo | `test_waits_while_a_worktree_session_is_recent` (worktree a 3 min: sem uv/aifw, arquivo e `applied` intactos; depois com registro antigo a rodada aplica); `test_session_in_a_folder_with_brackets_postpones` (pasta principal, caminho com colchetes). Script `:64-67`. |
| 4 | Pasta em outra branch: branch e arquivos iguais, só a instalação atualiza | `test_other_branch_keeps_the_folder_and_completes_when_back_on_main` (HEAD e branch iguais, 1 uv, 0 aifw, `applied` vazio; ao voltar à main completa). Script `:72-73`, `:95`. |
| 5 | Alteração local que conflita: fica intacta e a pessoa é avisada | `test_local_change_that_conflicts_stays_intact` (texto local intacto, exit != 0, "merge" no log, 1 `msg`, `enable` não chamado); `test_merge_never_overwrites_an_ignored_local_file` cobre o arquivo ignorado. Script `:74`, `:82-91`. |
| 6 | Falha do uv não marca o commit; nova tentativa; aviso uma vez por commit | `test_uv_failure_is_retried_and_warned_once_per_commit` (2 execuções chamam o uv, `applied` vazio, 1 `msg`, com uv ok a terceira aplica); `test_missing_uv_is_a_failure_not_a_success` (uv ausente do PATH conta como falha). Script `:23`, `:71`, `:82-91`. |

Cenários da spec: SCN-LOCAL-UPDATE-APPLY, -BUSY, -BRANCH, -DIRTY e -UV-FAILS têm teste correspondente (tabela acima), ligados em `traceability.yaml` a `TEST-LOCAL-UPDATE`, e os dois requisitos a `ADR-0081`. Também há testes para fetch sem rede (só log), renovação e não renovação da cópia do script, `-Install` (registro, repetição, falha do registro, recusa de worktree, raiz limpa) e pasta com colchetes. `evidence/update-local-tests.txt` registra 16 passados e ruff limpo.

### Gates

`aifw validate --change auto-update-local --write --json`, uma execução: build, cli-docs, context-integrity, lint, manifest, project-map, secret-scan, session-conformance, tests e typecheck em `pass`. O único bloqueio foi `independent-review`, por faltar esta linha `Resultado:`, o que se resolve com ela. Nenhum gate falhou por causa de CLI anterior à main. O gate `tests` cobre o diff (suíte completa), então não rodei a suíte avulsa. O `--write` criou `evidence/validation.json`, ainda não versionado.

### Documentação e artefatos

- `docs/claude-code.md` (seção "Atualização automática no Windows"), ADR-0081 e design batem com o script: tarefa a cada 10 min, janela de 15 min, `uv tool upgrade aifw-cli`, `merge --ff-only --no-overwrite-ignore origin/main`, `aifw claude enable` só na `main`, aviso por commit via `msg.exe`, arquivos de estado em `%LOCALAPPDATA%\aifw`, recusa de worktree no `-Install`, cópia do script só renovada se igual à `origin/main`, reversão por `Unregister-ScheduledTask`. Sem divergência encontrada.
- CHANGELOG: entrada em "Adicionado" com ADR, PRAC-36, migração (rodar o `-Install` uma vez) e limite (só Windows). O diff contra `origin/main` tem 18 arquivos, todos da mudança; sem arquivo alheio.
- ADR-0081 segue o formato dos vizinhos (status, data, impacto L2, change e PRAC, contexto, decisão, consequências, reversão), número único. Não há índice de ADRs a atualizar. `PROJECT_MAP.md` não lista `scripts/`, e o gate `project-map` passa.
- Rastreabilidade: tasks `done`, requisitos e cenários ligados; `independent-review-1.md` guardada em `evidence/`.

### Padrões do repositório

Script ASCII (confirmado, nenhum byte fora de ASCII), compatível com 5.1, comentários em inglês e só o porquê, como o cabeçalho declara. Teste segue o estilo dos demais (`test_hardening.GIT`, `tmp_path`, `pytest.mark.skipif` fora do Windows), ruff check e format limpos. Sem achado de padrão.

### Ressalvas (não bloqueiam)

1. Não verificado e declarado em ADR e design; só a pessoa confere depois do merge: tarefa real no Agendador de Tarefas, `git+https` real, `msg.exe` real e `aifw-hook.exe` realmente em execução durante o upgrade (só emulado na sonda). `-Install` e a tarefa só rodaram com dublês.
2. Fora da `main`, a cada 10 min o script repete o `uv tool upgrade` (cerca de 1 s) e registra no log; consequência aceita no design.
3. Continuam as ressalvas do adversário acima (`-Root .` relativo, aspa final em `-File`, `enable` alterando arquivos versionados), todas documentadas ou sem efeito na tarefa registrada.
4. `evidence/validation.json` foi gerado pelo `validate --write` e precisa entrar no commit com o resto da evidência.

Resultado: aprovado com ressalvas
