# Revisão independente — hook-control-false-positives

## Adversário

### Escopo revisado

Diff contra main (`python/aifw/hooks.py`, `tests_python/test_hooks.py`, skill em template e cópia, `docs/claude-code.md`, CHANGELOG, ADR-0054), comparado com `specs/claude-hook.delta.yaml`, design.md e os critérios do proposal.md. Comparei `aifw.hooks.evaluate` da worktree com o `hooks.py` de main (carregado por `git show main:python/aifw/hooks.py`) no mesmo projeto temporário (`init` dos testes). Scripts no scratchpad: `adv1.py` (escritas reais, main x novo), `adv2.py` e `adv3.py` (plano aprovado e `dirty_control`). Código opaco (`python - <<EOF`, `bash <<EOF`) ficou fora, conforme o design e o modelo de ameaça.

### Achados

**A1. Redirecionamento num trecho `git show|diff|log|status` escreve num arquivo de controle sem pedir (alta)**
- Onde: `python/aifw/hooks.py:201` (`writing_text` descarta o trecho git inteiro, junto com o destino do redirecionamento).
- Spec: REQ-HOOK-CONTROL-WRITES, "uma escrita real num arquivo de controle (sed -i, redirecionamento, ...) continua pedindo confirmação". A exclusão de `git diff/log` na mesma frase não justifica perder o destino `>`, que é uma escrita real.
- Cenário (adv1.py, mesmo projeto):
  - `git show HEAD~1:aifw.yaml > aifw.yaml`: main pedia "changes the AIFW control file aifw.yaml"; o novo não pede nada.
  - `git diff main -- x > .aifw/permissions.yaml`: main pedia; o novo não pede.
  - `git log --oneline > policies/core.yaml`: main pedia (`policies/`); o novo não pede.
- Agravante: `show` não está na lista da spec (add, commit, push, fetch, status, diff, log). O CHANGELOG e o código o incluem: é comportamento que ninguém pediu.

**A2. Escrita real por `xargs` ou variável deixa de pedir, inclusive no núcleo fixo (alta)**
- Onde: `python/aifw/hooks.py:189-206` (só procura o nome no trecho que tem `mutation`; quando o nome vem de um trecho de leitura do mesmo pipe ou de uma atribuição, ele some).
- Spec: REQ-HOOK-CONTROL-WRITES, a parte final ("rm, sed -i ... continua pedindo"). Essa parte exige que a escrita real continue pedindo, e os casos abaixo pediam em main.
- Cenário (adv1.py):
  - `grep -l foo policies/*.yaml | xargs sed -i s/a/b/`: main pedia (`policies/`); o novo não pede.
  - `ls .aifw/impasses/*.yaml | xargs rm -f`: main pedia (`.aifw/impasses/`, núcleo fixo); o novo não pede.
  - `echo aifw.yaml | xargs sed -i s/a/b/`: main pedia; o novo não pede.
  - `f=aifw.yaml && sed -i s/a/b/ "$f"`: main pedia; o novo não pede.
- São comandos que um agente escreve por engano, sem intenção de contornar (o `grep -l ... | xargs sed -i` é idiomático), então estão dentro do modelo de ameaça. O risco do design ("um trecho que escreve mas que o analisador marca sem mutation") não cobre isso: aqui o trecho que escreve está marcado, mas o nome ficou em outro trecho.

**A3. No shell, o plano aprovado libera arquivos de controle que não estão nos paths (alta)**
- Onde: `python/aifw/hooks.py:186` (`p.startswith(low)`: o prefixo de controle inteiro conta como planejado se qualquer path planejado estiver dentro dele) e `:325`.
- Spec: REQ-HOOK-CONTROL-PLANNED, "editar um arquivo de controle listado nos paths do tasks.yaml dela não deve pedir". O SCN-HOOK-CONTROL-PLANNED exige que um arquivo fora dos paths peça.
- Cenário (adv3.py). Plano aprovado com paths `.claude/skills/aifw-workflow/SKILL.md`, `.claude/agents/aifw-qa.md` e `policies/one.yaml`:
  - `sed -i s/a/b/ .claude/agents/aifw-adversary.md`: sem plano pede (`.claude/agents/aifw-`); com o plano, `''`. Muda as instruções de outro subagente revisor que o plano não lista.
  - `echo x > policies/core.yaml`: sem plano pede; com o plano, `''`.
  - `sed -i s/a/b/ .claude/skills/aifw-workflow/other.md`: sem plano pede; com o plano, `''`.
  - `rm -rf .claude/skills/aifw-workflow`: sem plano dá "destructive-write; changes the AIFW control file ..."; com o plano sobra só "destructive-write" (apagar a pasta inteira deixa de ser tratado como mudança de controle).
- Inconsistência: no mesmo projeto, um `Edit` de `.claude/agents/aifw-adversary.md` ou de `policies/core.yaml` continua pedindo (adv2.py). Só o shell abre a brecha, e o teste do diff não cobre um arquivo vizinho no mesmo prefixo.

### Ressalvas (sem reprovar)

- R1. `dirty_control` (`hooks.py:802`) não aplica o núcleo fixo. Com `.claude/settings.json` ou `.aifw/impasses/IMP-1.yaml` nos paths do plano e o arquivo alterado, `dirty_control` devolve `''` (adv2.py), e o commit não pede. A spec diz que o commit não pede "quando todos os arquivos de controle alterados estão nesses paths", então a leitura literal permite isso. Mas o design diz "O núcleo fixo não sai nem com o plano", e um impasse é uma aprovação assinada. A edição desses arquivos continua pedindo; vale decidir explicitamente.
- R2. Paths amplos no plano (`*`, `.aifw/`) liberam, por `fnmatch` ou prefixo, todos os controles fora do núcleo fixo, na edição e no commit. É coerente com "a pessoa aprovou esses paths", mas ninguém avisa a pessoa no momento da aprovação.
- R3. Sem prova de falha: o texto remontado em `writing_text` junta as palavras com espaço e só põe aspas quando há espaço. Um argumento com `|` ou `;` entre aspas é relido como separador. Os casos testados (`sed -i 's/a|b/c/' aifw.yaml`, aspas mistas) continuam pedindo.

Resultado: reprovado
