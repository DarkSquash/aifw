# Independent review — fewer-permission-prompts

## Security

Modelo: gemini-4-neon-high (Antigravity CLI, `--mode plan`); conversation_id: 50379480-3e90-4199-a2ff-e11ee0017933 (primeira rodada: df0a467d-76bb-427a-9d37-412239df8c2b, cortada na captura e repetida)

Escopo revisado: o diff de `python/aifw/hooks.py` (`evaluate`, conjunto `calm`), `python/aifw/shell.py` (`remote_hosts`, `remote_service`, `ruff_reads`), `aifw.yaml` (`linucao` na allowlist), mensagem de negação do revisor e a spec `claude-hook.delta.yaml` (REQ-HOOK-COMMIT-BESIDE-REMOTE, REQ-HOOK-SSH-ALLOWLIST, REQ-HOOK-REVIEWER-TEMP-GUIDE). Modelo de ameaça: erro do agente, não forja adversarial. Cada achado abaixo foi reproduzido chamando `aifw.hooks.evaluate` neste repo (`commits: allow`, `externalServices.writes: allowlist`, `linucao` na allowlist); `None` significa que roda sem perguntar.

### Achados provados

**1. `external-read` em `calm` deixa escrita local ao lado do commit sem pedir** — `python/aifw/hooks.py:752`
- Categoria: no AIFW, o hook passa a permitir o que devia pedir (não-objetivo da proposta: "commit ao lado de escrita local de arquivo continua pedindo").
- Cenário: `curl -o f.py https://x.com/a && git commit -m x`, `wget https://x.com/a.sh && git commit -m x`, `gh pr checkout 5 && git commit -m x`, `gh release download v1 -D .aifw && git commit -m x`. Os programas viram `external-read` (shell.py, `http_request` e ramo `gh`), mas gravam ou trocam arquivos da árvore, inclusive os de controle, que a checagem lê do git status antes do comando. Antes, `external-read` tornava o commit "misto" e pedia.
- Evidência: as quatro linhas retornam `None`; `echo x > f && git commit -m x` segue pedindo.
- Severidade: média.

**2. scp/rsync de host da allowlist gravam ou apagam arquivo local sem que o hook veja a escrita** — `python/aifw/shell.py:953` (com `hooks.py:752`)
- Categoria: no AIFW, política/arquivos de controle; entrada em comando de shell.
- Cenário: `scp linucao:/tmp/p.yaml .aifw/permissions.yaml` (sobrescreve a política), `rsync -a --delete linucao:/tmp/vazio/ .aifw/` (apaga `.aifw/`, contra o não-objetivo "apagar arquivo do AIFW continua pedindo") e `scp linucao:/tmp/a.yaml aifw.yaml && git add aifw.yaml && git commit -m sync`. O hook só emite `external-write` no serviço `linucao`; o destino local não vira `filesystem-write`. Antes, todos caíam em `remote-host` e pediam.
- Evidência: as três linhas retornam `None`. `scp -r outro:/x . && git commit -m x` segue pedindo (host fora da allowlist).
- Severidade: média.

**3. `ruff_reads` trata como leitura formas de `ruff check` que escrevem** — `python/aifw/shell.py:761-768`
- Categoria: no AIFW, o hook passa a permitir o que devia pedir; vale também no Bash de revisor (sem escrita).
- Cenário: `ruff check --add-noqa . && git commit -m x` (reescreve fontes com `# noqa`), `ruff check -o .aifw/permissions.yaml .` e `--output-file` (criam ou truncam o arquivo alvo), `ruff check --config "fix = true" . && git commit -m x` (liga o autofix sem `--fix`). `ruff_reads` só exclui argumentos que começam com `--fix`/`--unsafe-fixes`.
- Evidência: as três linhas retornam `None`; `ruff check --fix-only . && git commit -m x` pede. Antes da mudança, `ruff check` era programa desconhecido e o commit ao lado dele pedia. O `ruff` não está instalado nesta máquina: o efeito de gravação de `--add-noqa`, `-o`/`--output-file` e `--config` vem da documentação do ruff, não foi executado.
- Severidade: média.

**4. `remote_hosts` confunde o valor de uma opção agrupada ou de `-B` com o host de destino** — `python/aifw/shell.py:733-751`
- Categoria: no AIFW, o hook passa a permitir o que devia pedir (`REQ-HOOK-SSH-ALLOWLIST`: "para outro host continuam pedindo").
- Cenário: `ssh -vl linucao outro-host id` e `ssh -Ti linucao outro-host id` (o `linucao` é o valor de `-l`/`-i`; o host real é `outro-host`), `ssh -tJ linucao outro-host id`, `ssh -B linucao outro uptime`. A opção só consome o valor quando vem sozinha (`len(word) == 2`) e `B` não está em `SSH_VALUE_OPTIONS`; o primeiro não-opção vira o host.
- Evidência: as quatro linhas retornam `None`, e o ssh real conecta em `outro-host`/`outro`. `ssh -vp 22 linucao uptime` e `ssh -B eth0 outro uptime` pedem (erro para o lado seguro).
- Severidade: baixa (exige opção agrupada ou `-B`, raros), mas é uma ssh para host fora da allowlist que antes pedia.

### Ressalvas (sem prova suficiente para reprovar)

- `ssh -o Hostname=outro linucao id`, `-F outro.conf`, `-J outro linucao`, `-W outro-db:5432 linucao`, `-o ProxyCommand=...` e `rsync -e ...` rodam sem perguntar (confirmado: `None`). Desviam o destino ou executam comando local por opção que o hook não lê; exigem escolha deliberada, e o design já aceita que ssh para `linucao` roda qualquer coisa remota. Registrar na ADR-0072.
- Se o `pyproject.toml`/`ruff.toml` do projeto tivesse `fix = true`, `ruff check .` também gravaria (este repo não tem: só `target-version`, `line-length` e `lint.select`).
- A isenção do `filesystem-write` com `guarded` quando há `git push` na linha (`hooks.py:750-755`) é mais larga que o force push: vale para qualquer item `guarded` (`dd`, `shred`, SQL destrutivo). Não é brecha: o item `guarded` pede por conta própria (`dd if=/dev/zero of=x && git commit -m x && git push origin b` retorna `ask destructive-write`; o force push também).
- `ruff format -- --check` (arquivo literalmente chamado `--check`) conta como leitura; improvável.
- REQ-HOOK-REVIEWER-TEMP-GUIDE: a mensagem nova de negação aparece como esperado (o teste da mudança a cobre); sem achado.

Resultado: reprovado
