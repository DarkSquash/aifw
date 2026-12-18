# Independent review — fewer-permission-prompts

## Security

Rodada 2. Modelo: Claude (fallback; o Neon `gemini-4-neon-high` devolveu `response` vazio por falta de permissão `command` em modo headless, conversation_id: 40f3c21d-4468-4dfc-88cc-6a6e6ee152dc, então a revisão abaixo é minha).

Escopo revisado: as correções dos 4 achados da rodada 1 e o código novo em `python/aifw/hooks.py` (`evaluate`, `calm`, `beside_commit`, isenção do `guarded` com push) e `python/aifw/shell.py` (`remote_operands`, `remote_host`, `remote_service`, `ruff_reads`, ramo `gh`). Modelo de ameaça: erro do agente, não forja. Cada comando foi rodado por `handle` do hook (mesma entrada de `evaluate`) num repo temporário de teste com `commits: allow` e `linucao` na allowlist; `None` quer dizer que roda sem perguntar. Cerca de 140 comandos de sondagem (ssh/scp/sftp/rsync, ruff, gh, commit ao lado de escrita e de push).

### Rodada 1: situação

1. `external-read` em `calm` (curl, wget, `gh pr checkout`, `gh release download` + commit): corrigido. Os quatro pedem ("creates or rewrites a commit"); `gh pr view/create` + commit seguem sem pedir.
2. scp/rsync de host da allowlist com destino local: corrigido. `scp linucao:/tmp/p.yaml .aifw/permissions.yaml`, `rsync -a --delete linucao:/tmp/vazio/ .aifw/`, `scp linucao:/tmp/a.yaml aifw.yaml && git add ... && git commit` e `scp -r linucao:a .` pedem; `scp f linucao:/tmp/` e `rsync -a f linucao:/y/` rodam.
3. `ruff_reads`: corrigido para `--add-noqa`, `-o`/`--output-file`, `--config`/`-c`, `--watch`/`-w` (com commit ao lado, todos pedem). Mas a correção abriu uma regressão, achado A abaixo.
4. `remote_hosts` com opção agrupada e `-B`: corrigido. `ssh -vl linucao outro-host id`, `-Ti`, `-tJ` e `ssh -B linucao outro uptime` pedem; `ssh -vp 22 linucao uptime`, `ssh -vlp linucao outro id` (o `p` é o usuário do `-l`, host `linucao`) e `ssh linucao -l root` rodam, como o ssh real.

### Achados provados

**A. `ruff check --fix-only` voltou a contar como leitura** — `python/aifw/shell.py:781` (tupla `writes` de `ruff_reads`)
- Categoria: no AIFW, o hook passa a permitir o que devia pedir (não-objetivo da proposta: "commit ao lado de escrita local de arquivo continua pedindo").
- Cenário: `ruff check --fix-only . && git commit -m x` reescreve fontes (`--fix-only` aplica as correções e implica `--fix`) e o commit sai sem pedir. A rodada 1 tinha este comando pedindo, porque a primeira versão excluía qualquer argumento que começasse com `--fix`; a versão nova compara `a.split("=", 1)[0]` com a tupla exata (`--fix`, `--unsafe-fixes`, `--add-noqa`, `--output-file`, `-o`, `--watch`, `-w`), e `--fix-only` ficou de fora. `--fix-only=true` também.
- Evidência: `analyze("ruff check --fix-only .")` devolve `['read-only']` (`--fix` e `--unsafe-fixes` devolvem `['filesystem-write']`); `ruff check --fix-only . && git commit -m x` retorna `None`, enquanto `ruff check --fix . && git commit -m x` pede. Nenhum teste da mudança cobre `--fix-only`. O `ruff` não está instalado aqui; que `--fix-only` escreve vem da documentação do ruff.
- Severidade: baixa a média. Correção: pôr `--fix-only` na tupla (ou voltar a `startswith("--fix")`; `--fixable` é só seletor de regra) e cobrir em `test_ruff_with_write_or_config_options_is_not_read_only`.

### Ressalvas (sem prova de exploração relevante)

- Aceitas na ADR-0072 e confirmadas como `None`: `ssh -o Hostname=outro linucao id`, `-oProxyCommand=x`, `-W outro:22 linucao`, `-F`, `-J`. A ADR não cita `rsync -e`/`--rsh`: `rsync -a -e "ssh -J outro" f linucao:/y/` roda sem perguntar pelo mesmo motivo (opção que o hook não lê). Vale uma linha na ADR.
- `remote_operands` não consome o valor de opção longa separada do rsync (`--exclude PADRÃO`, `--filter X`, `--rsync-path X`). Um valor com `host:` na última posição esconderia um destino local (`rsync -a linucao:/x/ .aifw/ --exclude linucao:y`, que roda). Exige o padrão com `linucao:` depois do destino; não é erro plausível, só ressalva.
- Em rsync, `-p` e `-l` são flags (preservar permissões, links) mas entram em `SSH_VALUE_OPTIONS` e consomem a palavra seguinte; o efeito observado é só para o lado seguro (`rsync -ap linucao:/x/ .aifw/` pede). `sftp -s x linucao` também pede (o `s` não está na lista).
- Host comparado sem diferenciar maiúsculas (`ssh LINUCAO`) e `ssh linucao:22 uptime` rodam; o ssh real não os trata como o alias, sem efeito de segurança.
- Nome de host igual a outro serviço da allowlist (`ssh github`, `ssh npm`) viraria escrita nesse serviço; só se existir um alias ssh com esse nome. Improvável.
- Isenção do `guarded` com `git push` na linha (`hooks.py:756`): confirmada como não aberta; `dd ... && git commit && git push`, `rm -rf .aifw && git commit && git push` e force push seguem pedindo ("destructive-write", "deletes the AIFW file .aifw").
- `beside_commit` nos ramos `gh pr|issue` read e discuss: `gh pr diff 1 > f && git commit` e `gh pr checkout 1 && git commit` pedem; `gh pr close/reopen/comment/edit/ready` + commit rodam, como a spec manda (`gh pr close --delete-branch` apaga branch local, risco baixo e recuperável).
- REQ-HOOK-REVIEWER-TEMP-GUIDE: mensagem nova presente em `reviewer_change`; sem achado. Observado ao revisar: o hook trata `which agy`, `command -v` e `sed -i` do revisor como escrita e nega, e o texto de um script lido por `python` com `from aifw.hooks` dispara a trava de aprovação (comportamento já previsto, sem relação com esta mudança).

Resultado: reprovado
