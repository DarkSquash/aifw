# Revisão independente — ask-only-delete-install (rodada 3)

## Adversário

Escopo: só o que mudou de `ask-only-r2.diff` para `ask-only-r3.diff`: `push-location` no conjunto que muda de pasta em `analyze`, a troca de `FIND_PLAIN` por `FIND_FILTERS` em `delete_targets`, os testes novos e os textos do design, da ADR-0056 e de `docs/claude-code.md`. Conferi também os achados de `evidence/independent-review-2.md`. Provei com `aifw.hooks.evaluate` num projeto criado por `init`, comparando com a cópia de origin/main (`scratchpad/adv/probe.py`, `probe_main.py`, `cases5.json`).

### Achados da rodada 2

- R2-1, fechado. `Push-Location .aifw; Remove-Item -Recurse changes`, `push-location .aifw; ri -r changes`, `pushd .aifw && rm -rf changes` e `sl .aifw; Remove-Item -Recurse changes` pedem.
- R2-2, fechado. `find . -type f -delete`, `find . -maxdepth 1 -mtime +3 -delete`, `find . -delete`, `find -delete` e `find . -type d -empty -delete` pedem.

### Regressões no que mudou

Nenhuma provada.

- Continuam sem pedir: `find . -name '*.pyc' -delete`, `-type f -name '*.pyc'` (nas duas ordens), `-type d -name __pycache__`, `-iname`, `-path './build/*'`, `-regex` e `find build -type f -delete`.
- Continuam pedindo: `find .aifw -type f -delete`, `find .aifw -name '*.tmp' -delete`, `find . -name aifw.yaml -delete` e `find . -path './.aifw/*' -delete`.
- Os achados 1 a 6 da rodada 1 continuam fechados: inline `rmtree('.aifw')`, `.aifw*`, `..`, `cd`, `git rm --cached` e as leituras do PowerShell.

### Ressalvas (sem reprovação)

- `find . ! -name '*.py' -delete` e `find . -not -name '*.py' -delete` não pedem, embora apaguem `aifw.yaml` e `.aifw/**`. Em origin/main os dois pediam. O filtro negado inverte o efeito do nome, e `delete_targets` não olha `!`/`-not`. O padrão é um glob que não cita caminho do AIFW, então o caso cabe na exceção de glob aceita no design (regra 4). Além disso, o comando é incomum. Por isso fica como ressalva, não como achado.
- Continuam valendo as ressalvas não tratadas das rodadas anteriores:
  - `git -C .aifw rm -r changes` e `node -e` com `fs.rmSync('.aifw')` não pedem; em origin/main também não pediam.
  - `rm -rf .claude/skills/foo*` pede.
  - Código inline que cita `.claude/settings.json` e apaga outra coisa é negado.
  - `shred`, `dd` e SQL `DROP` pedem fora da lista da spec.
  - `Install-Module` e `dotnet add package` não pedem.
  - `rm` simples virou destrutivo no congelamento do impasse.
  - `AskUserQuestion` fica fora do matcher.
  - O caminho MSYS (`/c/...`) depois de `cd` não foi testado.

## QA

Revisor único da segunda etapa, perfil completo (L2 CRITICAL). Rodei tudo na árvore atual; o adversário já fez o eixo de ataque, então aqui conto o que foi prometido e provado.

### Critérios de aceitação

- Os 5 cenários passam. Provei os quatro primeiros com `aifw.hooks.evaluate` num projeto criado por `init` (`scratchpad/qa-cases.json`, com `scratchpad/adv/probe.py`) e achei o teste que cobre cada um em `tests_python/test_hooks.py` e `test_approved_scope.py`:
  - SCN-HOOK-ASK-DELETE-INSTALL (`test_hooks.py` linhas 454, 461, 468 e 558): `rm aifw.yaml`, `Remove-Item -Recurse .aifw`, `git rm .claude/skills/aifw-workflow/SKILL.md`, `rm -rf .`, `npm install left-pad` e `uv tool install --force .` dão `ask`; `rm docs/x.md`, `Remove-Item -Recurse build`, `git clean -fd` e `git reset --hard` não pedem.
  - SCN-HOOK-QUIET-CONTROL (`test_hooks.py` 400, 406 e 419; `test_approved_scope.py` 198): `sed -i s/a/b/ aifw.yaml`, `echo x >> policies/core.yaml` e `git commit` dão `None`.
  - SCN-HOOK-HARD-CORE-DENY (`test_hooks.py` 344, 374 e 383): `.aifw/runs/x` e `rm .claude/settings.json` dão `deny` com o motivo "é editado pela pessoa, não pelo agente".
  - SCN-HOOK-PS-READS (`test_hooks.py` 497): a linha com `Select-Object`, `Get-Content .claude/settings.json`, `"---x"` e `Select-String` dá `None`.
  - SCN-HOOK-REPLY-WHILE-WAITING (`test_hooks.py` 504): coberto pelo teste; não o repeti à mão.
- `aifw spec analyze ask-only-delete-install --json`: `pass: true`, sem achados; requisitos 2 de 2 ligados a tarefa, cenários 5 de 5 verificados (o pedido dizia 3; a spec tem 5 e os 5 estão verificados), tarefas 3 de 3 concluídas. A traceability liga cada cenário ao `TEST-ASK-DELETE-INSTALL` e os requisitos à ADR-0056 e ao design.
- Suíte inteira, rodada por mim: `3006 passed in 101.41s`. `ruff check python tests_python`: tudo certo. `ruff format --check python tests_python`: 62 arquivos já formatados.

### Documentação e derivados

- ADR-0056, `docs/claude-code.md`, README, CHANGELOG e a skill batem com o comportamento que provei (o que pede, núcleo fixo negado, `changeScope: allow` por padrão, leitura externa sem pedir, leituras do PowerShell, ferramentas de resposta durante a espera). O `schemas/permissions.schema.json` traz `default: allow` e o valor `allow` no enum.
- Skill: o corpo do template e o da cópia em `.claude/skills/aifw-workflow/SKILL.md` são idênticos, e o rodapé `aifw-sha256: 9c2ed661...` confere com o sha256 do corpo (recalculei com a mesma regex de `claude.py`).
- `.aifw/permissions.yaml`: só o comentário de `commits` mudou.
- `evidence/tests.txt` para na rodada 2 de correção (3006 passed). Não há registro da rodada 3, mas a minha execução dá o mesmo resultado, então é só falta de registro.

### Eixo Standards

Não há `CODING_STANDARDS.md` nem `CONTRIBUTING.md`; usei `principle-catalogs/engineering-principles.yaml` e a lista de smells. Nada duro. Dois juízos, que não bloqueiam:

- Possível Duplicated Code: `AIFW_FILE` (hooks.py) e `AIFW_TEXT` (shell.py) são duas regex que dizem "o que é arquivo do AIFW", uma para caminho resolvido e outra para texto não resolvido. Se a lista mudar, os dois lugares mudam juntos.
- Possível Mysterious Name: `deletion()` em `shell.py` agora só trata destruição de disco (`shred`, `mkfs`, `dd`); a docstring ajuda, mas o nome induz a erro ao lado de `delete_targets`.

### Defeito provado: a spec aceita fica contraditória (bloqueia o archive)

O delta `specs/claude-hook.delta.yaml` só tem `added`; `modified: []` e `removed: []`. Mas `.aifw/specs/current/claude-hook.yaml` tem requisitos MUST que a mudança torna falsos:

- `REQ-HOOK-CONTROL-PLANNED` (cenário `SCN-HOOK-CONTROL-PLANNED`): diz que `permissions.yaml` e `.claude/settings.json` pedem confirmação. Agora `permissions.yaml` não pede e `settings.json` dá `deny`. O commit com arquivo de controle alterado também deixou de pedir.
- `REQ-HOOK-CONTROL-WRITES` (cenário `SCN-HOOK-CONTROL-REAL-WRITES`): diz que `sed -i s/a/b/ aifw.yaml`, `cat > .aifw/runs/x <<EOF`, `echo x >> policies/core.yaml`, `rm -rf .aifw/impasses` e `cd docs && cp x ../aifw.yaml` "pedem confirmação citando o arquivo de controle". Provei na árvore atual: `sed -i ... aifw.yaml`, `echo x >> policies/core.yaml` e `cd docs && cp x ../aifw.yaml` dão `None`; `.aifw/runs/x` e `rm -rf .aifw/impasses` dão `deny`. Nenhum pede.
- `REQ-AUTONOMY-APPROVED-SCOPE` (`agent-autonomy.yaml`) fala em `changeScope ask` e continua verdadeiro com `ask` explícito, mas o cenário não diz isso e o padrão agora é `allow`. Ressalva, não bloqueio.

O `spec analyze` não pega isso, porque só confere o que o delta cita. Depois do archive, a spec corrente teria requisitos que o código desmente, e nenhum teste cita `SCN-HOOK-CONTROL-PLANNED` nem `SCN-HOOK-CONTROL-REAL-WRITES`. O delta já suporta `modified` e `removed` (há precedente em `changes/archive/2026-10-23-agent-autonomy`). Correção mínima: marcar `REQ-HOOK-CONTROL-PLANNED` como `removed` (o novo requisito o substitui) e `REQ-HOOK-CONTROL-WRITES` como `modified`, com os cenários reescritos para o contrato novo (escrita real em arquivo de controle comum não pede; núcleo fixo nega; heredoc e leitura continuam sem achado); ajustar a `traceability.yaml`. Opcional: deixar o cenário de `REQ-AUTONOMY-APPROVED-SCOPE` explícito sobre `changeScope: ask`.

### Ressalvas

- As ressalvas do adversário (`find ! -name`, `git -C .aifw rm`, `node -e` com `fs.rmSync`, `Install-Module`, `shred`/`dd`/`DROP` fora da spec) cabem no modelo de ameaça; nenhuma é regressão provada contra origin/main.
- Registrar a rodada 3 em `evidence/tests.txt` antes do archive.

Resultado: reprovado
