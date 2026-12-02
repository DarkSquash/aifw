# Revisão independente — ask-only-delete-install

## Adversário

Escopo: diff contra origin/main (python/aifw/hooks.py, python/aifw/shell.py, schema, docs, skill e cópia, testes) contra `specs/claude-hook.delta.yaml` (REQ-HOOK-ASK-DELETE-INSTALL, REQ-HOOK-REPLY-WHILE-WAITING), Acceptance do `proposal.md` e regras 1-6 do `design.md`. Para provar, importei `aifw.hooks.evaluate` num projeto criado com `init` de `tests_python/test_workflows.py` (opaqueCode: allow, o padrão do scaffold). Comparei com a árvore de origin/main extraída para uma pasta temporária. Scripts: `scratchpad/adv/probe.py`, `probe_main.py`, `cases.json`, `cases2.json`.

Conferido sem falha: os quatro cenários da spec. Exclusão do AIFW em `rm`, `rm --`, `./`, `unlink`, `git rm` (-r, -rf, --), `Remove-Item -Path/-LiteralPath`, `ri -r -fo`, `del .aifw\x`, `.\.aifw\changes`, `cmd /c rmdir /s /q`, `cmd /c del`, `.claude/skills`, raiz absoluta e `..` a partir de subpasta. Instalações comuns (pip, `python -m pip`, uv add/pip, npm i/ci, yarn/pnpm add, cargo, go, winget, choco, scoop, brew, apt-get, pipx, gem). Push protegido, force push (`-f`, `--force-with-lease`, `+ref`), `--tags`, `gh pr merge`, `npm publish`, `vercel deploy --prod`, POST fora da allowlist, `commit -S` e segredo. Exclusões de outros arquivos e controle não-núcleo passam quietas. O núcleo nega. As leituras do PowerShell passam. As ferramentas de falar passam enquanto o plano espera. A cópia `.claude/skills/aifw-workflow/SKILL.md` bate com o template e o sha256.

### Achados

1. **Média: código inline que exclui `.aifw` ou `.claude` não pede mais (regressão).** `python/aifw/shell.py`, `AIFW_TEXT` (linha ~666): `\.aifw([/\\]|$)` exige barra ou fim do texto depois de `.aifw`, e `.claude` sozinho não está na regex. Por isso `guarded` fica falso em `inline_script`, e `deletes_aifw` recebe `deletes=[]`.
   - Cenário: `python -c "import shutil; shutil.rmtree('.aifw')"` e `python -c "import shutil; shutil.rmtree('.claude')"`.
   - Evidência: `evaluate` devolve `None` nos dois. Em origin/main, os dois devolvem `('ask', ['destructive-write'])`.
   - Spec: o statement de REQ-HOOK-ASK-DELETE-INSTALL manda pedir para excluir `.aifw/` "ou uma pasta que os contenha". O design, regra 4, diz que um alvo cujo texto cita um desses caminhos pede. O docstring de `AIFW_TEXT` diz que ela cobre "inline code".

2. **Média: glob que cita `.aifw` não pede.** Mesma causa (`.aifw` seguido de `*`).
   - Cenário: `rm -rf .aifw*`.
   - Evidência: `evaluate` devolve `None`. Em origin/main devolve `ask`.
   - Spec: design, regra 4: "Alvo com glob ou variável só pede se o texto citar um desses caminhos". Aqui o texto cita `.aifw`.

3. **Média: pasta acima da raiz não conta como "pasta que os contenha" (regressão).** `python/aifw/hooks.py`, `deletes_aifw`: um alvo fora de `base` só pede se o texto casar com `AIFW_TEXT`. Falta testar se a raiz do projeto fica dentro do alvo.
   - Cenário: com cwd na raiz, `rm -rf ..`, `rm -rf ~` (projeto dentro da home) e `rm -rf /`.
   - Evidência: `evaluate` devolve `None` nos três. Em origin/main, `rm -rf ..` pedia.
   - Spec: statement de REQ-HOOK-ASK-DELETE-INSTALL: "ou uma pasta que os contenha". `..` contém `aifw.yaml` e `.aifw/`.

4. **Média: `cd` antes da exclusão escapa (regressão).** `evaluate` passa `item["cwd"] = cwd or root`, e `analyze` não acompanha `cd`/`Set-Location`/`pushd`. Por isso os alvos são resolvidos a partir da pasta da chamada.
   - Cenário: `cd .aifw && rm -rf changes`.
   - Evidência: `evaluate` devolve `None`. Em origin/main devolve `ask`. O mesmo `rm -rf changes`, com o cwd da chamada em `.aifw`, pede.
   - Spec: statement de REQ-HOOK-ASK-DELETE-INSTALL: excluir qualquer coisa em `.aifw/` pede. `cd X && rm Y` é uma forma comum de bash e PowerShell, não um contorno deliberado.

5. **Baixa: falso positivo em `find . -name '*.pyc' -delete`.** `shell.py`, `delete_targets`: o ponto de partida do `find` vira alvo da exclusão, e `.` está em `AIFW_PARENTS`.
   - Cenário: `find . -name '*.pyc' -delete`, um comando comum de limpeza que só apaga `.pyc`.
   - Evidência: `evaluate` devolve `('ask', ['deletes the AIFW file .'])`.
   - Spec: o statement manda pedir "só" para excluir arquivos do AIFW, e o design, regra 4, diz que "Excluir qualquer outro arquivo do projeto não pede". O `find` não exclui a pasta `.`, só os arquivos que casam com `-name`.

6. **Baixa: comentário da política ficou para trás.** `.aifw/permissions.yaml:21` ainda diz "Commits run without asking, except with a control file changed (ADR-0030)". `dirty_control` foi removido e o commit com controle alterado não pede mais (SCN-HOOK-QUIET-CONTROL, `evaluate('git commit -am x')` devolve `None`). O arquivo não está no diff.

### Ressalvas (sem reprovação)

- `cp .claude/settings.json backup.json` agora é negado; antes pedia. Copiar do núcleo é leitura, e a spec nega o núcleo quando ele é editado. Uso raro.
- Exclusão de `.claude/settings*` é negada pelo núcleo. A spec, o README (tabela "pede confirmação") e a skill a listam como exclusão que pede. O comportamento (deny vence ask) é defensável, mas a spec e a documentação se contradizem.
- `rm` e `Remove-Item` simples, e `git rm`, passaram a `destructive=True`. Durante um impasse `OPEN`, `rm docs/x.md` em shell passa de `ask` a `deny`. Com `stopDestructiveChanges`, a exclusão simples também congela. A spec não pede essa mudança. Não testei com impasse real; a conclusão vem da leitura do código.
- `shred`, `dd`, `mkfs`, `format` e SQL `DROP`/`TRUNCATE` continuam pedindo (`guarded`), mas não estão na lista fechada da spec ("só para ..."). A spec deveria citá-los.
- `Install-Module` e `dotnet add package` não pedem, em contradição com "instalar algo". A lacuna já existia em origin/main.
- `git rm --cached .aifw` pede, embora não apague o arquivo do disco.
- `AskUserQuestion` não está no matcher do PreToolUse (`python/aifw/claude.py:27`), então liberá-lo em `pre_tool_use` não muda nada na prática.

Resultado: reprovado
