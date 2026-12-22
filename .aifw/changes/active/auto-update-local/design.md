# Design — Atualização automática do aifw no PC

## Context

- A instalação atual é uma cópia feita da pasta principal. O `uv tool install --force .` depende da branch e dos arquivos que estiverem nela.
- O repositório é público e a `main` só recebe PR com os checks obrigatórios.
- O hook pede confirmação para `uv tool ...` dentro das sessões. Essa regra foi pedida pela pessoa.
- Cada chamada de ferramenta grava em `.aifw/runs/*.jsonl` da pasta da sessão, então a data desses arquivos mostra se há sessão trabalhando.

## Approach

Uma tarefa agendada do Windows, do próprio usuário e sem janela, roda a cópia de `scripts/update-local.ps1` guardada em `%LOCALAPPDATA%\aifw`, com `-Root` da pasta principal (para funcionar com a pasta em outra branch), a cada 10 minutos:

1. `git fetch origin main` na pasta principal. Se `origin/main` é o último commit aplicado, termina.
2. Se algum `.aifw/runs/*.jsonl` da pasta principal ou de `.claude/worktrees/*` mudou nos últimos 15 minutos, termina e tenta na próxima.
3. `uv tool upgrade aifw-cli`, com a ferramenta instalada de `git+https://github.com/DarkSquash/aifw@main`.
4. Se a pasta principal está na `main`: `git merge --ff-only --no-overwrite-ignore origin/main` e `aifw claude enable`. Em outra branch, pula os dois e não marca o commit como aplicado, para completar quando a pasta voltar à `main` (o upgrade sem novidade custa ~1 s).
5. Com tudo certo, grava o commit aplicado e renova a cópia do script a partir de `scripts/`. Com falha no upgrade, no merge ou no enable, registra no log e avisa a pessoa uma vez por commit; falha do fetch (sem rede) só vai para o log. O `-Install` recusa rodar fora da pasta principal (`.git` precisa ser uma pasta), e a cópia do script só é renovada se `scripts/update-local.ps1` da pasta for igual ao da `origin/main`.

`update-local.ps1 -Install`, rodado uma vez pela pessoa, instala a partir do GitHub (`uv tool install` sem `--force`), copia o script para `%LOCALAPPDATA%\aifw` e registra a tarefa.

## Decisions

- Tarefa agendada em vez de a sessão atualizar após o merge: a sessão precisaria de uma exceção na regra de instalação, atualizaria com outras sessões no meio do trabalho e não rodaria se a conversa já tivesse terminado.
- Script em vez de comando `aifw update`: no Windows, o `aifw.exe` em execução pode impedir a própria troca.
- Instalação a partir do GitHub em vez da pasta: a branch e as alterações locais da pasta deixam de afetar o hook.
- Instalação editável descartada: um arquivo quebrado na pasta para o hook de todas as sessões, como ocorreu em 2026-10-18.

## Risks and rollback

- Medido em `evidence/uv-probe.md` (instalação isolada): `uv tool upgrade` troca de commit com a versão em 0.5.0; com um lançador `aifw-hook.exe` preso sai com 1 e deixa a instalação antiga funcionando, e a rodada seguinte tenta de novo; `install --force` quebra a instalação com qualquer processo do venv vivo e não é usado. A troca de origem de diretório para git no `-Install` funciona sem `--force`, mesmo com o `python.exe` do venv vivo.
- Não verificado: lançador realmente em execução (só emulado) e `git+https` real.
- Uma sessão que volta a trabalhar durante os segundos da troca pode ter uma ação bloqueada pelo hook; repetir a ação resolve.
- Uma etapa sem nenhuma chamada registrada por mais de 15 minutos parece parada.
- Com sessões trabalhando sem pausa, a atualização espera.
- Rollback: `Unregister-ScheduledTask -TaskName aifw-update` e `uv tool install --force .` na pasta do aifw.
