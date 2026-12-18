# Independent review — fewer-permission-prompts

## Security

Rodada 3. Modelo: Claude (fallback); conversation_id: n/a (Neon indisponível, o `agy` não foi chamado nesta rodada).

Escopo revisado: só a correção do achado A da rodada 2 (`evidence/independent-review-2.md`), `ruff_reads` em `python/aifw/shell.py:775-785`, e os testes novos em `tests_python/test_fewer_prompts.py` (`test_ruff_with_write_or_config_options_is_not_read_only` com `--fix-only`; `test_ruff_fix_only_beside_a_commit_asks_and_no_fix_reads`). Modelo de ameaça: erro do agente, não forja (ADR-0034, ADR-0037).

### Verificação da correção

- `shell.py:783`: qualquer argumento que comece com `--fix` agora conta como escrita (`a.startswith(("-o", "--fix"))`); `--no-fix` e `--no-fix-only` não começam com `--fix` e seguem como leitura, o que está certo, porque desligam a correção.
- `pytest tests_python/test_fewer_prompts.py`: 44 passed.
- Sondagem com `analyze` e com `pre` (helpers de `tests_python/test_agent_autonomy.py`, repo temporário, script fora do projeto):
  - `filesystem-write`: `--fix`, `--FIX`, `--fix=true`, `--fix-only`, `--fix-only=true`, `. --fix` (flag no fim), `--unsafe-fixes`, `-o x`, `-ox`, `ruff --config x check .`.
  - `read-only`: `ruff check .`, `--no-fix`, `--no-fix-only`, `--show-fixes`, `--diff`, `--no-unsafe-fixes`, `--output-format json`, `--extend-fixable E`, `--unfixable E`.
  - Com commit ao lado: `ruff check --fix-only . && git commit -m x` e `--fix=true` pedem (`ask`); `--no-fix` e `--no-fix-only` com commit rodam (`None`).
- O achado A da rodada 2 está corrigido.
- A ADR-0072 (linha 22) agora cita `-e`/`--rsh` do rsync entre as ressalvas aceitas, como a rodada 2 recomendou.

### Achados provados

Nenhum.

### Ressalvas

- Flags curtas agrupadas: `ruff check -no x .` e `-eo x .` dão `read-only` (e `-no x . && git commit -m x` roda sem pedir), porque o teste é `startswith("-o")` e não olha um `o` dentro do grupo. Se o clap do ruff aceitar o grupo `-n`/`-e` + `-o <arquivo>`, isso grava o relatório em `x`. Não está provado: o `ruff` não está instalado aqui. Além disso, agrupar `-o` atrás de outra flag não é um erro plausível do agente; está fora do modelo de ameaça. O mesmo vale para `-nw` (watch), que não escreve sozinho.
- `--fixable E` agora conta como escrita (falso positivo; é só um seletor de regra). Fica do lado seguro: no pior caso, pede uma permissão a mais.
- `fix = true` no `pyproject.toml`/`ruff.toml` faz `ruff check .` corrigir arquivos sem `--fix`, e o hook o trataria como leitura. Este repo não tem essa chave (busca sem resultado). Em outro projeto que tenha, o efeito é reescrever fontes locais, que seguem fora do commit (`git commit -m` sem `-a` não inclui o que não está no stage). O risco é baixo; registro só como ressalva.

## Adversário

Modelo: gemini-4-neon-high (Antigravity CLI, `--mode plan`); conversation_id: 3d72d123-e9d8-48f4-8e08-5b24db0c34c8 (a primeira chamada, d9724ef8-3f5b-4ee8-89c9-8a78a90a242a, voltou vazia porque o `agy` tentou um comando de shell e a permissão foi negada em modo headless; a segunda, com leitura por ferramenta de arquivo, respondeu).

Escopo revisado: o diff inteiro da mudança contra `claude-hook.delta.yaml` (REQ-HOOK-COMMIT-BESIDE-REMOTE, REQ-HOOK-SSH-ALLOWLIST, REQ-HOOK-REVIEWER-TEMP-GUIDE), `proposal.md` (Scope, Non-goals, Acceptance), `design.md` e a ADR-0072: `python/aifw/hooks.py` (`reviewer_change`, `mixed` em `evaluate`), `python/aifw/shell.py` (`remote_operands`, `remote_host`, `remote_service`, `ruff_reads`, `beside_commit` do `gh`), os quatro templates de revisor, a skill, `aifw.yaml`, docs, CHANGELOG e `tests_python/test_fewer_prompts.py`. Modelo de ameaça: erro do agente, não forja (ADR-0034, ADR-0037).

### Conferência

- Os três cenários da spec passam. Sondagem com `pre` e `evaluate` (helpers de `tests_python/test_agent_autonomy.py`, repo temporário, script fora do projeto; ~230 comandos):
  - Rodam (`None`): `git add -A && git commit -m x && git push -u origin b && gh pr create ...`, `ruff check . && git commit -m x`, `ruff format --check --diff . && git commit -m x`, `ssh -o BatchMode=yes linucao uptime`, `scp f user@linucao:/tmp/`, `sftp linucao`, `rsync -az d linucao:/d`.
  - Pedem (`ask`): `echo x > f && git commit -m x`, `rm f && git commit -m x`, `ruff check --fix ...`, `ssh outro uptime`, `ssh -J linucao outro`, `scp linucao:f ./`, `gh pr checkout 5 && git commit`, `gh release download ... && git commit`, `curl -o`/`wget` com commit.
- A isenção de `guarded` quando há `git push` não abre brecha: `dd`, `mkfs`, `DROP TABLE`, `python -c "os.remove('.aifw/...')"` e `rm .aifw/...` ao lado de `git commit && git push` seguem pedindo por conta própria (`destructive-write`).
- `pytest tests_python`: 1493 passed.

### Achados provados

Nenhum que reprove. Os pontos abaixo o Neon classificou como achados; eu os reproduzi e os rebaixei a ressalvas, pelo motivo dado em cada um (nenhum quebra um cenário da spec; todos falham para o lado de pedir confirmação, exceto o item 1b, que exige uma ordem de argumentos que o agente não usa).

### Ressalvas

1. `rsync` e as opções que levam valor (`shell.py:733-751`, `SSH_VALUE_OPTIONS` aplicado ao rsync). Reproduzido com `linucao` na allowlist:
   - a) Falso pedido: `rsync -az ./d linucao:/srv/d --exclude node_modules` pede (o valor da opção longa vira "destino local"); `rsync -az --chown user:group ./d linucao:/srv/d` pede (`user:group` lido como host `user`); `rsync -az ./d -P linucao:/srv/d` pede (`-P` engole o operando seguinte). Contraria a letra de REQ-HOOK-SSH-ALLOWLIST para essas formas, mas o hook não conhece a aridade das opções longas do rsync, o design aceita que destino local pergunte, e o erro cai no lado seguro. Com a opção antes dos operandos ou com `=` (`--exclude=x`), roda.
   - b) Liberação indevida, só com ordem incomum: `rsync -a linucao:/tmp/p.yaml -P .aifw/permissions.yaml` e `rsync -avP outro:/tmp/a linucao:/tmp/b` dão `None`, porque `-P` (e `-p`, `-l`, `-o`, `-D` etc., que no rsync não levam valor) engole o operando seguinte. O primeiro é um destino local liberado, que antes da mudança pedia; o segundo o rsync recusa por conta própria (dois remotos). Pôr uma flag entre origem e destino não é um erro plausível; os agrupamentos comuns (`-avP`, `-rlptgoD` antes dos operandos) engolem a origem e deixam o destino à vista, e então pedem. Fora do modelo de ameaça. Se quiser fechar: tratar as letras de valor do rsync à parte (`e`, `f` e `T` só) em vez de reusar a tabela do ssh.
2. `sftp` (`shell.py:739`): `sftp -p linucao` pede (no sftp `-p` preserva datas, não leva valor; a porta é `-P`); `sftp -s linucao outro` roda, porque `-s` leva valor no sftp e não está na tabela. Forma rara; falso pedido no primeiro caso.
3. Caixa do nome: com `externalAllowlist: [Linucao]`, `ssh Linucao uptime` e `scp f user@Linucao:/tmp/` pedem, porque `remote_service` devolve o host em minúsculas e a checagem de `permissions.py` compara com o texto da allowlist. O `aifw.yaml` deste repo usa `linucao`; `ssh LINUCAO uptime` com a allowlist em minúsculas roda. Sem impacto aqui; para fechar, devolver o nome como está na allowlist.
4. Esquemas de URI: `sftp sftp://me@linucao/tmp` e `scp f scp://me@linucao:22/tmp/` pedem (só `ssh://` é removido de `remote_host`); `rsync://linucao/mod` pede, e isso está certo (é o daemon do rsync, não ssh). Falso pedido, forma rara.
5. Escopo do `beside_commit` (`shell.py` do `gh`, `hooks.py` `mixed`): `git commit -m x && gh api repos/o/r/pulls/1`, `&& gh repo view`, `&& ssh linucao uptime` e `&& scp f linucao:/tmp/` ainda pedem. A spec e a proposta só listam `gh pr create/view`, `git push` e `ruff`, então não é falha da spec; mas o texto de `design.md` (item 1 de Approach: "ganha `external-read` e `external-write`") e a ADR-0072 (Decisão 1) descrevem um conjunto mais largo do que o código (marca `beside_commit` só em `gh pr`/`gh issue`, sem `checkout`). Ajustar o texto do design e da ADR, ou ampliar o código se a pessoa quiser commit ao lado de `ssh` para a allowlist.
6. ADR-0072 (Decisão 4, linha 17) diz que "os quatro revisores e a skill `aifw-workflow` trazem a mesma orientação" de usar Write; a skill traz só a orientação de commitar em chamada própria (a busca por "Write" em `SKILL.md` não acha nada). REQ-HOOK-REVIEWER-TEMP-GUIDE só exige a mensagem do hook e os quatro revisores, ambos atendidos; é só texto da ADR a corrigir (tirar "e a skill" da frase ou acrescentar a orientação à skill).
7. Menores, do Neon e conferidos: `ruff -q check . && git commit` (opção global antes do subcomando) ainda pede, porque `ruff_reads` exige `check` como primeiro argumento (lado seguro); `ruff check -cfile.toml .` (valor colado) passa como leitura (só importa se o arquivo tiver `fix = true`, mesma classe da ressalva da rodada de Security); `ssh [::1] id` e `ssh ssh://u@[::1]/` pedem (colchetes do IPv6 não são tratados; forma rara); os testes novos não checam o texto "creates or rewrites a commit" do cenário nem a presença da orientação nos quatro templates (o teste da mensagem do hook existe).

## QA

Revisor único em L2: o adversário não deixou achado provado, então conferi também o eixo Spec, além de Standards, sem subagentes. Modelo de ameaça: erro do agente, não forja (ADR-0034, ADR-0037).

### Critérios e evidência

- REQ-HOOK-COMMIT-BESIDE-REMOTE / SCN-HOOK-COMMIT-BESIDE-REMOTE: coberto por `tests_python/test_fewer_prompts.py`. `test_commit_beside_remote_or_read_only_work_runs` (`PUSH_PR`, `gh pr view`, `ruff check .`, `ruff format --check .` rodam, `None`); `test_commit_beside_local_writes_still_asks` (`echo x > f`, `rm f`, `ruff check --fix`, `ruff format .`, programa desconhecido pedem); `test_mixed_commit_message_names_the_commit` (texto "creates or rewrites a commit"). Código: `python/aifw/hooks.py` (`mixed`, com `pushes`, `calm` e a marca `beside_commit`) e `python/aifw/shell.py` (marca em `gh pr`/`gh issue`, sem `checkout`; `ruff_reads`). Download no commit (`curl -o`, `wget`, `gh pr checkout`, `gh release download`) pede: `test_commit_beside_a_download_into_the_tree_asks`.
- REQ-HOOK-SSH-ALLOWLIST / SCN-HOOK-SSH-ALLOWLIST: `test_ssh_to_an_allowlisted_host_runs_and_others_ask` (ssh com `-o`, `user@`, `ssh://` com porta, scp, rsync e sftp: pedem sem allowlist, rodam com `linucao`), `test_ssh_to_another_host_still_asks`, `test_ssh_grouped_options_do_not_hide_the_real_host`, `test_scp_and_rsync_into_the_project_ask_even_for_an_allowlisted_host`, `test_rsync_and_sftp_option_values_do_not_hide_the_destination`. `aifw.yaml` traz `linucao` em `spec.externalAllowlist`. Código: `remote_operands`, `remote_host`, `remote_service` e as tabelas `*_VALUE_OPTIONS` e `RSYNC_LONG_VALUES` em `shell.py`.
- REQ-HOOK-REVIEWER-TEMP-GUIDE / SCN-HOOK-REVIEWER-TEMP-GUIDE: mensagem de `reviewer_change` (`hooks.py`) testada em `test_reviewer_shell_write_is_denied_with_the_write_tool_guide`; os quatro templates em `templates/claude/agents/` trazem "ferramenta Write num caminho fora do projeto", testado em `test_reviewer_templates_carry_the_write_tool_guide` (parametrizado nos quatro). O "Write passa" do cenário é comportamento já existente (Write fora do projeto liberado ao revisor), dito na proposta.
- Suíte e gates, rodados por mim: `python -m pytest tests_python`, 1499 passed (145 s), igual a `evidence/tests.txt`; `test_fewer_prompts.py` sozinho, 50 passed; `python -m ruff check python tests_python`, all checks passed; `ruff format --check`, 60 arquivos já formatados.
- Ressalvas do adversário reconferidas: 1 e 2 (tabelas do rsync e do sftp) corrigidas em `shell.py` e testadas (`--exclude node_modules` depois do destino, `-P` antes da origem e `sftp -p linucao` agora rodam; `rsync -a linucao:/tmp/p.yaml -P .aifw/permissions.yaml` pede). 5 e 6 (texto): `design.md` (Approach 1) e ADR-0072 (Decisão 1) agora dizem `beside_commit` só em `gh pr`/`gh issue`, exceto `checkout`; a Decisão 4 diz que a skill traz só "commit em chamada própria", o que bate com `SKILL.md` (sem "Write"). Os testes que faltavam (texto "creates or rewrites a commit" e orientação nos quatro templates) foram acrescentados. Seguem abertas só as ressalvas 3, 4 e 7 (caixa do nome, URIs `sftp://`/`scp://`, colchetes IPv6, `ruff -q check`): falsos pedidos de forma rara, no lado seguro.
- Documentação e artefatos: ADR-0072 criada (status accepted, Impact L2, Change, Contexto/Decisão/Consequências/Reversão, como as ADR-0070 e 0071); `docs/claude-code.md` atualizado nos dois pontos (acesso remoto com `sftp` e allowlist; commit misto); CHANGELOG com entrada em "Alterado"; `traceability.yaml` liga os três cenários ao `evidence/tests.txt`; `tasks.yaml` lista os três requisitos; `approval.md` gravado pelo hook. `.claude/agents` e `.claude/skills` são cópias geradas e fora do git (PRA-14); só `templates/` conta, e foi alterado.
- Efeitos relacionados: `REMOTE_SHELL` já incluía `sftp` (`shell.py:85`); `scp` não aparece em outro arquivo além dos listados (docs, testes, change), então não há outra lista a atualizar. No `gh`, `lowered[1]` é protegido por `len(lowered) > 1`.

### Standards

Fontes: `AGENTS.md` (só regras universais de comunicação e escopo), `pyproject.toml` (ruff: py311, linha 110, regras E4/E7/E9/F, conferidas acima), `.gitattributes` (`eol=lf`; `hooks.py`, `shell.py`, o teste e a ADR sem CR) e as convenções do código vizinho. Não há `CONTRIBUTING.md` nem `CODING_STANDARDS.md`.

- Nenhuma violação de padrão documentado. Convenções seguidas: comentários e docstrings em inglês, documentação em português, `# fmt: skip` nos conjuntos multilinha como no `BUILD_VALUE_OPTIONS` vizinho, `# noqa: F811` nos fixtures importados (há precedente em outros 3 arquivos de teste), arquivo de teste novo em vez de inchar os existentes.
- Sinais de smell (juízo, não violação):
  - Possível Duplicated Code: `lowered[0] in {"pr", "issue"}` aparece três vezes no bloco do `gh` (`discussion=`, `beside_commit=`, `discuss`). Uma variável local resolveria; não vale reprovar.
  - `ruff_reads`: `"-o"` está em `writes` e de novo em `startswith(("-o", "--fix"))`; redundância inofensiva.
  - As quatro tabelas `*_VALUE_OPTIONS` são conjuntos de letras escritos como `set("...")`, escolhidos por nome em `remote_operands`; ficam legíveis ao lado do `BUILD_VALUE_OPTIONS`. Sem ação.
- Sem generalidade especulativa (cada tabela e cada marca tem teste) e os nomes dizem o que fazem (`remote_operands`, `ruff_reads`, `beside_commit`).

### Ressalvas

1. As ressalvas 3, 4 e 7 do adversário e as de Security (`-no x`, `fix = true` em config, `-cfile.toml`) seguem abertas: formas raras, no lado seguro, nenhuma contradiz um cenário da spec.
2. `docs/claude-code.md` não menciona a orientação de Write ao revisor (parágrafo "Subagentes"); a spec não exige, é complemento opcional.
3. Não conferi o `ruff` real contra `ruff check -no x`, e não rodei uma sessão ao vivo do hook: a verificação foi por testes e leitura do código (um script de sondagem meu foi negado pelo próprio hook de revisor).

Resultado: aprovado com ressalvas
