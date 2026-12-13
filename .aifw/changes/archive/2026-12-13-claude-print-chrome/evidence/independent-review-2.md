# Revisão independente — claude-print-chrome (rodada 2)

## Adversário

Escopo: correção do achado 1 da rodada 1 (`evidence/independent-review-1.md`). Revisei `git diff HEAD` de `python/aifw/shell.py` (`CLAUDE_PRINT_BLOCKERS`, `CLAUDE_SKIP_ENV`, `forges_prompt`) e de `tests_python/test_agent_autonomy.py`, além de `specs/agent-autonomy.delta.yaml` (then[2]), `proposal.md` (Acceptance), ADR-0063, `design.md`, CHANGELOG e `docs/claude-code.md`. Não reabri as ressalvas da rodada 1 que já foram postas fora do escopo.

Conferido sem achado:
- `--safe-mode` e `--restricted` agora são negados, também como `--safe-mode=true`, em maiúsculas (`--SAFE-MODE`), com `claude.exe` e com `--chrome` antes de `-p`. Para todos esses casos, `analyze(...)` retorna `approval: True`.
- `CLAUDE_CODE_SIMPLE=1 claude -p --chrome x` e `env CLAUDE_CODE_SIMPLE=1 claude -p --chrome x` são negados (`approval: True`).
- Não houve regressão no caminho liberado: `claude -p --chrome x`, `claude --print --chrome x`, `claude -p --chrome "gera imagem"`, `--model sonnet` e `--output-format json` seguem com `approval: False`. `claude -p sim` segue com `approval: True`.
- `tests_python/test_agent_autonomy.py`: 163 passed.
- O ADR-0063 e o `design.md` agora citam `--safe-mode`, `--restricted` e as variáveis de ambiente. O ADR também registra que a lista segue a CLI 2.1.346 e precisa ser revista quando a CLI mudar, como a rodada 1 sugeriu.

### Achado 1 (média): a variável definida por `export` no mesmo comando passa pela regra

- Onde: `python/aifw/shell.py`, `forges_prompt`, na linha `claude = bool(CLAUDE_SKIP_ENV.search(text)) or ...`. O `text` recebido é só o segmento do `claude` (`segment_requests`, `text = " ".join(words)`, linha 833), não o comando inteiro.
- Contra o quê: `specs/agent-autonomy.delta.yaml`, then[2], diz que segue negado "salvo com uma flag que [...] desliga a governança (--bare, --safe-mode, --restricted, as variáveis CLAUDE_CODE_SIMPLE e CLAUDE_CODE_SAFE_MODE no comando, ...)". A Acceptance de `proposal.md` repete o texto: "as variáveis `CLAUDE_CODE_SIMPLE` e `CLAUDE_CODE_SAFE_MODE` no comando". O `design.md` e o ADR-0063 também.
- Cenário: o agente roda, numa única chamada do Bash, `export CLAUDE_CODE_SAFE_MODE=1 && claude -p --chrome "gera imagem"` (ou com `;`). A variável está no comando e vale para o `claude`, que sobe em modo seguro, sem hooks. O mesmo acontece com `CLAUDE_CODE_SAFE_MODE=1 bash -c "claude -p --chrome x"`: o comando interno é analisado sem a atribuição de fora. É o mesmo efeito do achado 1 da rodada 1, que só ficou fechado para a forma `VAR=1 claude ...`.
- Evidência (`python -c "from aifw.shell import analyze; ..."`, em `python/`):
  - `'claude -p --chrome x'` → `filesystem-write`, `approval: False`. A nova `test_claude_print_with_chrome_is_not_a_forged_reply` exige que este caso não seja negado.
  - `'export CLAUDE_CODE_SIMPLE=1; claude -p --chrome x'` → `filesystem-write`, `approval: False`.
  - `'export CLAUDE_CODE_SAFE_MODE=1 && claude -p --chrome x'` → `filesystem-write`, `approval: False`.
  - `'CLAUDE_CODE_SAFE_MODE=1 bash -c "claude -p --chrome x"'` → `filesystem-write`, `approval: False`.
  - Para comparar: `'CLAUDE_CODE_SIMPLE=1 claude -p --chrome x'` → `approval: True`.
  - A classificação é igual à do caso liberado, então a decisão do hook também é. Não chamei `handle` direto, porque o próprio hook nega ao revisor código que importa `aifw.hooks`.
- Correção sugerida: procurar `CLAUDE_SKIP_ENV` no comando inteiro, e não só no segmento. Por exemplo, passar o comando original até `forges_prompt`, ou marcar a atribuição/`export` que aparece antes no mesmo comando. Depois, acrescentar `export CLAUDE_CODE_SAFE_MODE=1 && claude -p --chrome x` à lista de negados em `test_the_agent_cannot_feed_the_hook_a_reply`.

### Ressalvas (não reprovam)

1. `$env:CLAUDE_CODE_SIMPLE=1; claude -p --chrome x` (PowerShell) é classificado como `opaque`, sem `approval`. Pela regra de código opaco, o hook pede confirmação em vez de negar. Não conferi a decisão final.
2. `set CLAUDE_CODE_SIMPLE=1 && claude -p --chrome x` (forma do cmd) não é negado. No Git Bash, `set` não exporta a variável, então ali não há efeito. Dentro de `cmd /c` haveria efeito, mas não testei.
3. Falso positivo: o regex procura em todo o texto do segmento, inclusive no prompt. Por isso, `claude -p --chrome "fala sobre CLAUDE_CODE_SIMPLE"` é negado. O erro é para o lado seguro e o caso é raro.

Resultado: reprovado
