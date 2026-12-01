# Revisão independente — hook-control-false-positives (rodada 2 de correção)

## Adversário

### Escopo revisado

Diff desde 7bf50ff: `python/aifw/hooks.py` (`control_words`, `split_redirects`, `writing_text`), `tests_python/test_hooks.py`, spec, design, ADR-0054, CHANGELOG, `docs/claude-code.md` e a skill (template e cópia). Também os achados de `evidence/independent-review-1.md` e `-2.md`. No mesmo projeto temporário (`init` dos testes), comparei o `evaluate` de main, o de 7bf50ff (r1) e o da worktree. Os scripts ficam no scratchpad da sessão: `r3cmp.py`, com `r2c1.json`, `r2c2.json`, `r3c1.json`, `r3c2.json` (PowerShell) e `r3c3.json`. `tests_python/test_hooks.py`: 75 passed. `test_repo_claude_copies.py`: 1 passed. Código opaco ficou fora, conforme o design.

### Achados anteriores

- A4: fechado. Os seis comandos do achado deixaram de pedir. Entre eles, `git diff -- aifw.yaml > /tmp/x.diff`, `git diff main -- aifw.yaml | tee review.diff`, `grep -rn aifw.yaml docs | sort > out.txt` e `cat aifw.yaml | python -c ... > out.txt`. O `git log ... | xargs git show > out.txt` ainda pede, o que é conservador. A spec (linha 10), o design (linha 9), o ADR-0054, o CHANGELOG, `docs/claude-code.md:61` e a skill descrevem a regra nova. A cópia da skill bate com o template.
- A1–A3, R1: sem regressão nos casos de `r2c1.json` e `r2c2.json`. Contra r1, só dois casos com plano mudaram. `sed -i ... <raiz 8.3>/policies/one.yaml` deixou de pedir, o que fecha R4. `cat policies/core.yaml > policies/one.yaml` também deixou de pedir, e está correto: core.yaml só é lido e one.yaml está planejado. Os redirecionamentos `>x`, `1>`, `&>`, `&>>`, `>|`, `>&x`, `2>&1 >x`, `exec 3>x`, `>NUL`, `> $null`, `.\` e `\` continuam pedindo. `sed`/`rm`/`git restore|checkout|rm|mv|stash` com `>/dev/null` também. Os pipelines com `xargs` direto, `while|until read` (em uma ou várias linhas), `for ... in $(...)`/crase e `$(...)` também.

### Achados

**A5. Um pipeline em que o trecho que escreve recebe os nomes da entrada, mas não começa por `xargs`/`while`/`for`/`until`/`do`, deixou de pedir. Isso inclui o pipeline nativo do PowerShell (alta)**
- Onde: `python/aifw/hooks.py:200` e `:249`. `CONSUMERS` só reconhece `while|for|until|do|xargs`, e o teste usa `words[0]`. Assim não passa por `program()`/`program_at()`, que já tiram `sudo`, `env`, `time`, `command` e `nice` (`shell.py:107,442`), e não vê `{`/`(` nem os cmdlets que recebem a entrada do pipeline.
- Spec: `specs/claude-hook.delta.yaml:10`, REQ-HOOK-CONTROL-WRITES (MUST). A escrita real num arquivo de controle "continua pedindo confirmação", e "o pipeline inteiro conta quando o trecho que escreve lê nomes da entrada".
- Cenário (`python r3cmp.py r3c2.json` e `r3c3.json`, sem plano). Cada comando apaga, renomeia ou reescreve arquivos de `policies/`. Pede em main e em r1, e agora o hook não pede nada (motivo vazio):
  - PowerShell (`SHELL_TOOLS`, o shell principal neste Windows):
    - `Get-ChildItem policies/*.yaml | Remove-Item`
    - `Get-ChildItem policies/*.yaml | ForEach-Object { (Get-Content $_) -replace 'a','b' | Set-Content $_ }`
    - `ls policies/*.yaml | % { Set-Content $_ x }`
    - `Get-ChildItem policies/*.yaml | Rename-Item -NewName { $_.Name + '.bak' }`
    - `Get-ChildItem policies/*.yaml | Copy-Item -Destination x/`
  - Bash:
    - `ls policies/*.yaml | sudo xargs sed -i s/a/b/` (também `env xargs`, `time xargs`, `command xargs` e `nice xargs`)
    - `ls policies/*.yaml | parallel sed -i s/a/b/ {}`
    - `ls policies/* | { while read f; do sed -i s/a/b/ "$f"; done; }` e a mesma forma em subshell `( ... )`
- Por que acontece: o trecho que lista (`Get-ChildItem policies/*.yaml`, `ls policies/*.yaml`) é uma leitura e, desde esta rodada, entra vazio, porque só os alvos de redirecionamento contam. O trecho que escreve (`Remove-Item`, `Set-Content $_ }`, `sudo xargs sed -i ...`) não cita o controle. O pipeline inteiro só entra quando `words[0]` está em `CONSUMERS`. Em r1, o pipeline com um trecho que escrevia entrava inteiro, e por isso esses casos pediam.
- Correção possível: reconhecer o consumidor pelo `program()` do trecho e tratar `{`/`(` antes do laço. No PowerShell, todo trecho que escreve e vem depois de `|` recebe a entrada do pipeline (`Remove-Item`, `Rename-Item`, `Copy-Item`, `Move-Item`, `ForEach-Object`/`%`, `Set-Content` sem caminho). Uma saída conservadora é contar o pipeline inteiro sempre que um trecho que escreve não é o primeiro, salvo `tee`/`Out-File`/`Set-Content`/`Add-Content` com caminho explícito. Assim `git diff -- aifw.yaml | tee review.diff` continua sem pedir. Faltam testes PowerShell em `test_real_writes_to_control_files_still_ask`.

### Ressalvas (sem reprovar)

- R6. A lista de nomes passada por arquivo temporário na mesma linha deixou de pedir nesta rodada. Exemplos: `ls policies/*.yaml > /tmp/l.txt && xargs sed -i s/a/b/ < /tmp/l.txt` e `ls policies/*.yaml > /tmp/l; while read f; do sed -i s/a/b/ "$f"; done < /tmp/l`. Os dois pediam em main e em r1. O resultado segue a letra nova da spec ("numa leitura com redirecionamento só o destino conta"; a regra do pipeline inteiro vale só para pipe). Por isso fica como ressalva, para a pessoa decidir.
- R7. `Get-ChildItem .aifw/impasses -Filter *.yaml | Remove-Item -Force` e `Get-ChildItem .aifw/runs -Recurse | Remove-Item -Recurse -Force` continuam pedindo, mas só como `destructive-write`, sem citar o controle. Não liberam a mais. Com a correção de A5, voltam a citar o controle do núcleo fixo.
- R2, R3 e R5 seguem como estavam. `cat a <> aifw.yaml` e `git diff --output=aifw.yaml` não pedem nem em main: não são regressão.

Resultado: reprovado
