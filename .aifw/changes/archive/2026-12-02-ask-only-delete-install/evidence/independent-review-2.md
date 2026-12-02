# Revisão independente — ask-only-delete-install (rodada 2)

## Adversário

Escopo: só o que mudou de `ask-only.diff` para `ask-only-r2.diff`:
- `deletes_aifw` com `within`, pais da raiz e `expanduser`;
- `AIFW_TEXT` nova;
- `find -delete` com filtro (`FIND_PLAIN`);
- `git rm --cached`;
- acompanhamento de `cd` em `analyze` (`join_dir`);
- `.claude/settings*` só como núcleo fixo, com spec, docs, skill e `.aifw/permissions.yaml` alinhados.

Conferi contra a spec, o design e os achados de `evidence/independent-review-1.md`. A prova vem de `aifw.hooks.evaluate` num projeto criado por `init`, comparado com uma cópia de origin/main. Scripts em `scratchpad/adv/` (`probe.py`, `probe_main.py`, `cases3.json`, `cases4.json`).

### Achados da rodada 1

1. Inline `shutil.rmtree('.aifw')` e `('.claude')`: fechado, ambos pedem.
2. `rm -rf .aifw*`: fechado, pede.
3. `rm -rf ..`, `~` e `/`: fechado, pedem.
4. `cd` antes da exclusão: **parcial**. `cd`, `pushd` e `Set-Location` pedem, mas `Push-Location` ficou de fora (achado R2-1).
5. `find . -name '*.pyc' -delete`: fechado, não pede. A correção, porém, abriu o achado R2-2.
6. Comentário de `.aifw/permissions.yaml`: fechado.

Extras conferidos:
- `git rm --cached aifw.yaml` e `git rm -r --cached .aifw` não pedem.
- `git rm aifw.yaml` pede.
- `rm .claude/settings.json` é negado.
- Spec, README, `docs/claude-code.md`, skill e ADR não listam mais `.claude/settings*` entre as exclusões que pedem.
- A cópia `.claude/skills/aifw-workflow/SKILL.md` bate com o template e o sha256 `9c2ed661…`.

Sem regressão:
- `rm -rf .claude/worktrees/*`, `rm -rf /tmp/x`, `rm -rf ../other-proj`, `cd .aifw && cd .. && rm -rf build`, `rm -rf build`, `git clean -fd` e `git reset --hard` não pedem.
- Os cenários SCN-HOOK-ASK-DELETE-INSTALL e SCN-HOOK-PS-READS continuam passando.

### Achados novos

**R2-1. Média: `Push-Location` antes da exclusão escapa (regressão, resto do achado 4).**
- Onde: `python/aifw/shell.py`, `analyze`. O conjunto `{"cd", "set-location", "sl", "pushd", "chdir"}` não tem `push-location`, o nome canônico do cmdlet (`pushd` é só o apelido dele).
- Cenário: PowerShell `Push-Location .aifw; Remove-Item -Recurse changes`.
- Evidência: `evaluate` devolve `None`. Em origin/main devolve `('ask', ['destructive-write'])`. Com `Set-Location .aifw` em vez de `Push-Location`, o mesmo comando pede.
- Spec: o statement de REQ-HOOK-ASK-DELETE-INSTALL manda pedir para excluir qualquer coisa em `.aifw/`.

**R2-2. Baixa: `find . -type f -delete` apaga `aifw.yaml` e `.aifw/` sem pedir (regressão da correção do achado 5).**
- Onde: `shell.py`, `delete_targets`. Qualquer opção fora de `FIND_PLAIN` vira filtro, inclusive `-type f`, que não restringe nada que importe aqui. Com isso o ponto de partida `.` só conta se ele mesmo for arquivo do AIFW.
- Cenário: `find . -type f -delete` na raiz apaga todos os arquivos do projeto, entre eles `aifw.yaml`, `.aifw/**` e `.claude/skills/aifw-*`.
- Evidência: `evaluate` devolve `None`. Em origin/main devolve `ask`. O teste novo `test_deletion_round_one_corrections` fixa esse caso como `None`.
- Spec: o statement de REQ-HOOK-ASK-DELETE-INSTALL manda pedir para excluir `aifw.yaml` e `.aifw/`. O design, regra 4, só dispensa a confirmação para "glob ou variável" que não cita um caminho do AIFW, e `-type f` não é glob. O ADR-0055 (item 5) descreve a regra do filtro, mas a spec e o design não a cobrem para um filtro que não restringe o nome. `find . -name '*.yaml' -delete` também não pede, mas esse caso cabe na exceção de glob aceita no design, então fica como ressalva.

### Ressalvas (sem reprovação)

- `git -C .aifw rm -r changes` não pede: a pasta de `git -C` não entra no `workdir`. Em origin/main também não pedia.
- `node -e "require('fs').rmSync('.aifw',{recursive:true})"` não pede: `DELETES` não reconhece `rmSync`. Em origin/main também não pedia.
- `python -c "...json.load(open('.claude/settings.json')); shutil.rmtree('build')"` é negado. O código inline que exclui algo vira escrita inteira, e citar o núcleo nega. Caso raro.
- `rm -rf .claude/skills/foo*` pede (falso positivo leve): `AIFW_TEXT` casa `.claude/skills` sem exigir o prefixo `aifw-`.
- `cd /c/Users/.../proj/.aifw && rm -rf changes` (caminho MSYS do Git Bash): `Path('/c/...')` resolve para `C:\c\...` no Windows, fora da raiz. Não testei.
- Continuam valendo as ressalvas da rodada 1 que não foram tratadas: `shred`, `dd` e SQL `DROP` pedem fora da lista da spec; `Install-Module` e `dotnet add package` não pedem; `rm` simples virou destrutivo no congelamento do impasse; `AskUserQuestion` fica fora do matcher.

Resultado: reprovado
