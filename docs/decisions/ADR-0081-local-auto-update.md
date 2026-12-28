# ADR-0081: Atualização automática do aifw no PC

- Status: accepted; `uv tool` deixou de pedir confirmação pelo [ADR-0090](ADR-0090-ask-only-what-matters.md)
- Date: 2026-12-22
- Impact: L2
- Change: `auto-update-local`, PRAC-36

## Contexto

Depois de cada merge a pessoa rodava à mão `git pull`, `uv tool install --force .` e `aifw claude enable` na pasta do aifw. A instalação era uma cópia da pasta principal: dependia da branch e dos arquivos que estivessem nela, e uma atualização no meio de uma sessão trocava o hook de todas as sessões abertas. O hook pede confirmação para `uv tool ...` dentro das sessões, regra mantida a pedido da pessoa.

A sonda da `TASK-PROBE` (`evidence/uv-probe.md`, uv 0.12.7) mediu no Windows, com `UV_TOOL_DIR` isolado:

- `uv tool upgrade aifw-cli` troca de commit mesmo com a versão em 0.5.0; sem novidade custa ~1 s.
- Com `aifw-hook.exe` em uso o upgrade sai com 1 e a instalação antiga segue funcionando; `uv tool install --force` nessa situação, ou com só o `python.exe` do venv vivo, apaga o ambiente e deixa a ferramenta quebrada.
- `uv tool install "git+...@main"` sem `--force` troca a origem de diretório para git sem recriar o venv, mesmo com o `python.exe` vivo, e o `upgrade` passa a seguir a `main`.

## Decisão

1. Tarefa agendada `aifw-update` do usuário atual (sem admin, sem janela: `conhost.exe --headless powershell.exe ...`), a cada 10 min, `MultipleInstances IgnoreNew`, limite de 30 min. Roda `scripts/update-local.ps1 -Root <pasta principal>`.
2. A instalação passa a vir de `git+https://github.com/DarkSquash/aifw@main` (repositório público, `main` só recebe PR com os checks obrigatórios), instalada por `-Install` com `uv tool install` sem `--force`. O comando do dia a dia é `uv tool install --upgrade git+https://github.com/DarkSquash/aifw@main`, nunca `install --force`. Até 2026-12-28 era `uv tool upgrade aifw-cli`, que segue a origem gravada: com o aifw reinstalado da pasta local, respondia "Nothing to upgrade" e o commit era marcado como aplicado (PRAC-76). Instalação editável fica descartada: um arquivo quebrado na pasta pararia o hook de todas as sessões, como em 2026-10-18.
3. Cada rodada: `git fetch origin main` (falha de rede só vai ao log); termina se a `origin/main` é o commit aplicado; adia se algum `.aifw/runs/*.jsonl` da pasta principal ou de `.claude/worktrees/*` mudou há menos de 5 min, ou se há um processo do `aifw` instalado (mesmo caminho) em execução; `uv tool install --upgrade`; só com a pasta na `main`, `git merge --ff-only --no-overwrite-ignore origin/main`, `aifw claude enable` e `aifw claude install`. Em outra branch pula os três e não marca o commit como aplicado, para completar quando a pasta voltar à `main`. Nunca troca de branch, nem faz stash, reset, checkout ou clean. Com o commit aplicado, uma notificação do Windows ("aifw atualizado" e o commit) sai de um `powershell` filho; falha nela só vai ao log. O `aifw claude install` foi acrescentado em 2026-12-25 (PRAC-60), porque o comando global `/aifw` ficava desatualizado depois dos merges. A notificação foi acrescentada no mesmo dia e na mesma issue, porque não dava para saber quando o PC estava atualizado. Em 2026-12-28 (PRAC-76) a espera caiu de 15 para 5 min, a pedido da pessoa, o processo do `aifw` em execução passou a adiar e o comando passou a ser o do item 2.
4. Falha no `upgrade` ou no `merge`/`enable`/`install` (incluindo `aifw-hook.exe` em uso e alteração local que conflita): vai ao log, o `msg.exe` avisa uma vez por commit e a próxima rodada tenta de novo.
5. Estado em `%LOCALAPPDATA%\aifw`: `update.log`, commit aplicado, commit já avisado e uma cópia do script. A tarefa roda a cópia, para funcionar com a pasta em outra branch; depois de um merge bem-sucedido, a cópia é renovada a partir de `scripts/`.
6. Limite conhecido: depois do PR da PRAC-30 (ADR-0079), projeto, worktree ou pasta em outra branch sem `aifw claude enable` tem o passo negado, com o comando que corrige na mensagem; a tarefa não roda o `enable` neles.

## Consequências

- Sem comandos manuais depois do merge; com sessões trabalhando sem pausa, a atualização espera.
- Uma sessão que volta a trabalhar durante os segundos da troca pode ter uma ação negada pelo hook; repetir a ação resolve. Uma etapa sem chamada registrada por mais de 5 min parece parada (era 15 até 2026-12-28, PRAC-76); um comando do `aifw` instalado ainda em execução, como um `aifw validate` longo, também adia.
- O `enable` só roda na pasta principal: outros projetos com AIFW e worktrees já abertas continuam com as cópias antigas em `.claude/` até alguém rodar o `enable` neles, embora o executável instalado seja o novo.
- O hook não vê o `uv` dentro do script, então rodar o script pelo agente não pede a confirmação de instalação do ADR-0025. O `-Install` é para a pessoa rodar; ele recusa pasta que não seja a principal (worktree ou fora de repositório).
- As dependências do PyPI seguem as faixas do `pyproject.toml` e não passam pela `main`, como no install manual.
- Sessões de projetos fora da pasta do aifw não contam como ativas, embora usem o mesmo executável do hook.
- Sem `msg.exe` a falha só aparece no `update.log`.
- Se um commit alterar `.claude/settings.json` ou `.gitignore` com mudança local neles (o `enable` pode deixá-los alterados), o merge recusa, a pessoa é avisada e a instalação já foi atualizada; é preciso limpar o arquivo à mão. O `--no-overwrite-ignore` faz o merge recusar também quando o commit novo passa a versionar um arquivo local ignorado, em vez de apagá-lo.
- A cópia do script só é renovada quando `scripts/update-local.ps1` da pasta é igual ao da `origin/main`; senão a cópia antiga fica e o log diz.
- Não verificado: troca de origem e upgrade com um `aifw-hook.exe` realmente em execução (só emulado) e `git+https` real. O `-Install` e a tarefa registrada não foram rodados contra o Windows real nos testes, só com dublês.
- Só Windows PowerShell 5.1 ou superior; Linux e macOS ficam fora.

## Reversão

`Unregister-ScheduledTask -TaskName aifw-update -Confirm:$false` e `uv tool install --force .` na pasta do aifw, sem sessão aberta.
