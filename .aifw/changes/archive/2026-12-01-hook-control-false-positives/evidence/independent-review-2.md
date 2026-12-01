# Revisão independente — hook-control-false-positives (rodada 1 de correção)

## Adversário

### Escopo revisado

Diff desde 4431b40 (`python/aifw/hooks.py`, `tests_python/test_hooks.py`, ADR-0054, CHANGELOG, `evidence/tests.txt`), os achados de `evidence/independent-review-1.md` e a spec `specs/claude-hook.delta.yaml`. Comparei, no mesmo projeto temporário (`init` dos testes), o `evaluate` de main, o de 4431b40 (r0) e o da worktree. Os scripts ficam no scratchpad da sessão: `r2cmp.py` com `r2c1.json` (sem plano) e `r2c2.json` (com plano aprovado). `tests_python/test_hooks.py`: 62 passed. Não rodei ruff: o hook nega `ruff format --check` a um revisor. Código opaco ficou fora, conforme o design.

### Achados da rodada anterior

- A1 (redirecionamento em `git show|diff|log` sem pedir): fechado. `git show HEAD~1:aifw.yaml > aifw.yaml`, `git diff main -- x > .aifw/permissions.yaml` e `git log --oneline > policies/core.yaml` voltam a pedir, como em main.
- A2 (`xargs` e variável): fechado. `grep -l foo policies/*.yaml | xargs sed -i ...`, `ls .aifw/impasses/*.yaml | xargs rm -f`, `echo aifw.yaml | xargs sed -i ...`, `f=aifw.yaml && sed -i ... "$f"` e também `ls policies/*.yaml | while read f; do sed -i ... "$f"; done` pedem.
- A3 (o plano libera controles vizinhos no shell): fechado. Testei com um plano que lista `policies/one.yaml`, `.claude/agents/aifw-qa.md` e `.claude/skills/aifw-workflow/SKILL.md`. Os quatro casos do achado pedem, e também `sed -i ... policies/one.yaml policies/core.yaml`, `... && echo x > policies/core.yaml`, `cp policies/core.yaml policies/one.yaml`, `mv policies/one.yaml policies/core.yaml`, `ls policies/ | xargs sed -i`, `git checkout main -- policies`, `tar -xf x.tar -C policies`, `f=policies/core.yaml; sed -i ... "$f"`, `policies/one.yaml,policies/core.yaml` e `policies/one.yaml:policies/core.yaml`. Continuam sem pedir o arquivo planejado (`policies/one.yaml`, `./...`, `.\policies\one.yaml`), `ls policies/one.yaml | xargs sed -i` e `aifw.yaml`.
- R1 (`dirty_control` libera o núcleo fixo): fechado (`hooks.py:821`). O teste novo cobre `.aifw/impasses/`. `.claude/settings.json` listado no plano também continua pedindo, na edição e no shell.
- Falsos positivos da spec: `cat > probe.py <<EOF ... aifw.yaml`, `git checkout -b x && grep aifw.yaml docs`, `git add <skill> && git commit` e o heredoc que cita `.aifw/runs/` continuam sem pedir. `gh pr create --body-file - <<EOF` com `.aifw/runs/` no corpo também não pede. `gh pr create --body "... aifw.yaml"` pede em main, em r0 e agora: não é regressão desta rodada.

### Achados

**A4. A spec diz que os trechos `git status|diff|log` e os trechos de leitura ficam fora da busca. O código desta rodada procura nos dois, e spec, design e docs não foram ajustados (média)**
- Onde: `python/aifw/hooks.py:38` (`NON_WRITING_GIT` perdeu `status`, `diff` e `log`) e `:209-220` (um pipeline com um trecho que escreve entra inteiro).
- Spec: `specs/claude-hook.delta.yaml:10`, REQ-HOOK-CONTROL-WRITES: "procurar o nome de um arquivo de controle só nos trechos que escrevem, sem o corpo dos heredocs e sem os trechos git add, commit, push, fetch, status, diff e log".
- Cenário (`r2cmp.py r2c1.json`, sem plano). O nome do controle aparece só como leitura ou dado, e o destino da escrita não é um controle. Os três comandos pediam em main, não pediam em r0 e voltam a pedir agora ("changes the AIFW control file ..."):
  - `git diff -- aifw.yaml > /tmp/x.diff`
  - `git log -p -- .aifw/permissions.yaml > out.txt`
  - `git diff main -- aifw.yaml | tee review.diff`
  - Também: `grep -rn aifw.yaml docs | sort > out.txt`, `cat aifw.yaml | python -c 'import sys' > out.txt` e `git log --format=%H -- aifw.yaml | head -1 | xargs git show > out.txt`.
- Artefatos divergentes. O ADR-0054 e o CHANGELOG foram reescritos para a regra nova ("não são git add|commit|push|fetch"; "um pipeline com um trecho que escreve entra inteiro"). Ficaram na regra antiga:
  - a spec (linha 10);
  - o `design.md` (linha 9: "não são `git add|commit|push|fetch|status|diff|log|show`"; "só nos trechos que escrevem");
  - `docs/claude-code.md:61` e a skill (template e cópia, linha 123), que dizem "citar o nome numa leitura ... não pede". Hoje uma leitura dentro de um pipeline que escreve pede.
- O A1 não pedia que a exclusão sumisse. Pedia que ela não engolisse o destino do redirecionamento. As duas exigências da linha 10 cabem juntas: tirar os trechos `git status|diff|log` e as leituras do pipeline, mas manter o destino de `>`/`>>`/`tee`; e incluir o pipeline inteiro só quando o trecho que escreve lê nomes da entrada (`xargs`, `while read`). A outra saída é manter o código e corrigir spec, design, docs e skill. Como a spec faz parte do plano aprovado, essa escolha fica com a pessoa.

### Ressalvas (sem reprovar)

- R4. Com o plano aprovado, `control_words` compara contra `Path(root).resolve()`. Quando o comando usa a raiz com nome curto 8.3 do Windows (`C:\Users\DARKSQ~1\...\policies\one.yaml`) e `resolve()` expande o nome, o prefixo não sai, e um arquivo planejado pede confirmação. O erro é conservador: pede a mais, não libera a mais. `cd policies && sed -i ... one.yaml` também pede a mais nesse fluxo. `cp policies/one.yaml policies/one.yaml.bak` também pede, porque o `.bak` não está nos paths.
- R5. Uma atribuição entra no texto quando algum trecho escreve. Por isso `msg='ajusta aifw.yaml' && echo "$msg" > notes.txt` pede, como pedia em main. Na mesma linha, `body='... .aifw/runs/ ...' && gh pr create --body "$body"` também pede. Não é regressão diante de main.
- R2 e R3 da rodada anterior seguem como estavam: não foram tratados e não reprovam.

Resultado: reprovado
