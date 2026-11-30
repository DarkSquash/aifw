# Revisão independente — delegation-verdict (rodada de correção 1)

## Adversário

Escopo: só o diff desde a revisão anterior (`round1.diff`): `hooks.delegation_gap` (ramo sem veredito com `assessment.blocker`), `hooks.save_verdict` (`reason`), `hooks.assessed_here` (grava `unavailable` em falha, saída sem JSON ou status diferente de `recorded`), os comentários e as docs (`docs/claude-code.md`, ADR-0053), além de `test_audit_features.py` e dos testes novos em `test_delegation_verdict.py`. A referência é o achado 1 de `evidence/independent-review-1.md`, comparado com `design.md` (Approach 3 e 4, Decisions), `proposal.md` (Scope, Non-goals, AC2–AC4) e REQ-ASSESSOR-DELEGATION-GUARD. Rodei tudo com `PYTHONPATH="python;tests_python" python -m pytest` a partir do worktree, com as sondas numa pasta temporária fora do projeto.

### Achado 1 da rodada anterior: corrigido

A sonda original `scratchpad/probe/test_probe.py::test_unavailable_assessor_short_first_prompt_blocks_forever` agora passa: um `aifw change assess` que falha (`exit_code=1`, stdout vazio) grava `unavailable`, e a delegação seguinte passa. `test_real_cli_unavailable` falha de propósito, porque só imprime a saída real da CLI (`(1, '', 'NOT_READY: offline')`). Isso confirma que o caminho é o mesmo do achado. O PostToolUseFailure também está coberto: `failed()` devolve verdadeiro, e a falta de `tool_response` resulta em `unavailable`. Sem veredito e sem chave, `delegation_gap` passa por `blocker`, como prevê o design (Approach 4a). `tests_python/test_delegation_verdict.py`: 26 passed.

### Achado 2: qualquer comando de shell que contenha o texto "aifw change assess" apaga o veredito gravado e desliga o guarda (severidade média, regressão desta correção)

- Onde: `python/aifw/hooks.py:788` (`ASSESS_COMMAND.search(command)` busca o padrão em qualquer ponto da linha) somado a `hooks.py:792-801`, que agora transforma em `unavailable` toda saída que não é JSON.
- Spec violada:
  - `design.md`, Approach 3, diz "todo comando shell `aifw change assess` ... grava". Um `grep` ou um `git log` que apenas citam o texto não são esse comando.
  - REQ-ASSESSOR-DELEGATION-GUARD: "deve ser negada ... quando o executor escolhido fica abaixo da cascata do veredito".
  - SCN-ASSESSOR-DELEGATION-BELOW: "em L3 CRITICAL aifw-executor só passa com model opus".
  - AC3 do `proposal.md`.
- Cenário:
  1. A sessão tem veredito `L3-CRITICAL` gravado, e `aifw-quick` é negado.
  2. A sessão principal roda `grep -rn "aifw change assess" docs/`. É uma ação comum neste repositório, porque docs, skill, ADR e a própria mensagem de negação citam o comando.
  3. A busca de `ASSESS_COMMAND` casa, o stdout do grep não é JSON e `assessed_here` grava `{status: unavailable, reason: "aifw change assess returned no verdict"}` por cima do veredito. Pela regra "último vence", o veredito L3 CRITICAL some.
  4. `Agent` com `aifw-quick` passa (`delegation_gap` devolve `None` para `unavailable`). Uma tarefa L3 CRITICAL vai para o Haiku sem aviso.
  5. O mesmo acontece com `git log --grep "aifw change assess"`, `git commit -m "... aifw change assess ..."` ou um heredoc que escreva esse texto.
- Por que é regressão: na rodada anterior, a saída do grep fazia o `json.loads` falhar, o `except` descartava o resultado e o veredito ficava. Agora, toda saída que não é JSON vira `unavailable`.
- Evidência: a sonda `C:/Users/DARKSQ~1/AppData/Local/Temp/claude/6fa660cf58752ec7/55e8ca9a-0e42-4f9a-b4dd-32fc07ead792/scratchpad/probe3/test_probe3.py` dá 3 failed. Para `grep -rn "aifw change assess" docs/` e para `git log --oneline --grep "aifw change assess"`, o arquivo de veredito passa a `{'status': 'unavailable', 'path': None, ..., 'reason': 'aifw change assess returned no verdict'}`, e `delegate(project, "aifw-quick")` devolve `None` em vez de `deny`.
- Correção sugerida (não aplicada): reconhecer o comando pelo programa e subcomando já analisados pelo parser de shell do hook (o mesmo que separa `&&`, `;` e `|` e ignora texto entre aspas), e não por busca no texto cru. Outra opção: gravar `unavailable` só quando o comando de fato for `aifw change assess`.

### Ressalvas (não reprovam)

1. `aifw change assess --help`, ou um `aifw change assess` com erro de uso (flag errada, `--change` inexistente), também grava `unavailable` por cima de um veredito `recorded` e libera `aifw-quick` (terceiro caso da sonda acima). O `design.md` (Approach 3) pede isso de forma literal ("qualquer que seja o resultado"), então está conforme a spec. Ainda assim, um erro de digitação do agente apaga um L3 CRITICAL. Corrigir o achado 2 não resolve este caso: seria preciso manter um veredito `recorded` quando a nova execução não produz veredito.
2. As ressalvas 1, 2, 4 e 5 da rodada anterior ficam como estavam. A ressalva 3, de texto, foi tratada em `docs/claude-code.md`, no comentário de `hooks.py:496` e em `test_audit_features.py:61`.

Resultado: reprovado
