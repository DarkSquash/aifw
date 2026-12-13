# Revisão independente — claude-print-chrome (rodada 3)

## Adversário

Escopo: só a correção do achado 1 da rodada 2 (`evidence/independent-review-2.md`): `CLAUDE_CODE_SIMPLE` e `CLAUDE_CODE_SAFE_MODE` definidas por `export`, depois de `;` ou fora de `bash -c` não eram negadas. Revisei `git diff` de `python/aifw/shell.py` (a marca `chrome_print` em `segment_requests` e a busca de `CLAUDE_SKIP_ENV` no comando inteiro em `analyze`) e de `tests_python/test_agent_autonomy.py`. Comparei com `specs/agent-autonomy.delta.yaml` (then[2]: "as variáveis CLAUDE_CODE_SIMPLE e CLAUDE_CODE_SAFE_MODE no comando") e com a Acceptance de `proposal.md`. Não reabri o que já ficou fora do escopo.

### O achado da rodada 2 foi fechado

Testei com `analyze(...)` em `python/`. Todos os casos abaixo agora dão `approval: True`:

- Os quatro cenários da rodada 2: `export CLAUDE_CODE_SAFE_MODE=1 && claude -p --chrome x`, `export CLAUDE_CODE_SIMPLE=1; claude -p --chrome x`, `CLAUDE_CODE_SAFE_MODE=1 bash -c "claude -p --chrome x"` e `export CLAUDE_CODE_SIMPLE=1; bash -c "claude -p --chrome x"`.
- Separação por quebra de linha.
- `bash <<EOF` com `export` e `claude`.
- `sh -c 'bash -c "..."'` aninhado.
- `declare -x`.
- Nome da variável em minúsculas.
- `claude.exe`.
- `cmd /c "..."`.
- `$(claude ...)`.
- `{ ...; }`.
- Função `f() { ...; }; f`.
- Os prefixos `env`, `timeout`, `nohup`, `nice`, `sudo`, `time`, `command` e `exec`.
- `cd sub && ...`.
- Execução em segundo plano com `&`.

`... | xargs claude -p --chrome` é classificado como `opaque` (pede confirmação, como antes).

### Sem regressão

- Caminho liberado: `claude -p --chrome x`, `claude --print --chrome x`, `claude -p --chrome "gera imagem"` e `ls; claude -p --chrome x` seguem com `approval: False`.
- Caminho negado: `claude -p sim` segue com `approval: True`.
- A marca `chrome_print` só é lida em `analyze`. O hook (`hooks.py:395`) e os chamadores em `indirect.py` usam apenas `kind`, `unknown` e `approval`.
- `dict(r, ...)` copia o pedido, então o cache `_READ` não é alterado.
- Suíte completa: `python -m pytest tests_python` deu 1292 passed.

### Ressalvas (não reprovam)

1. Problema antigo do analisador, fora deste diff: o comando dentro de `( ... )`, de `if ...; then ...; fi` ou de `for ...; do ...; done` não é reconhecido como `claude`. A primeira palavra do segmento passa a ser `(`, `then` ou `do`. Com isso, `(claude -p sim)`, `if true; then claude -p sim; fi` e também `(claude -p --chrome --bare x)` dão `approval: False`. O diff não mexe em `segments` nem em `program`, então o problema já existia em `claude -p sim` antes da mudança. Ele também alcança as flags e variáveis desta mudança, por exemplo `export CLAUDE_CODE_SIMPLE=1; (claude -p --chrome x)`. Vale um card próprio que trate `(`, `then`, `do`, `else` e `elif` como prefixos.
2. O mesmo falso positivo da rodada 2, agora no comando inteiro: qualquer menção a `CLAUDE_CODE_SIMPLE` no comando nega um `claude -p --chrome` que esteja nele, por exemplo `grep CLAUDE_CODE_SIMPLE x; claude -p --chrome y`. O erro é para o lado seguro.

## QA

Revisor único de QA (eixo Standards, mais critérios, evidência, testes e docs). Sem perfil leve: o adversário rodou (rodadas 1 a 3) e não provou defeito na rodada 3.

### Critérios da proposta (Acceptance)

1. `claude -p --chrome "gera imagem"` e `claude --print --chrome ...` não são negados. Coberto por `test_claude_print_with_chrome_is_not_a_forged_reply` (`tests_python/test_agent_autonomy.py`). Conferi com `analyze(...)`: `claude -p --chrome x` e `claude --print --chrome x` dão `approval: False`.
2. Continuam negados `claude -p sim` e `claude -p --chrome` com as flags e variáveis listadas. Coberto pelos casos novos em `test_the_agent_cannot_feed_the_hook_a_reply`: `--resume`, `-c`, `--session-id=x` (forma `=`), `--bare`, `--settings`, `--dangerously-skip-permissions`, `--permission-mode`, `--safe-mode`, `--restricted`, `CLAUDE_CODE_SIMPLE`/`SAFE_MODE` inline, com `env`, com `export` em `&&` e em `;`, dentro de `bash -c`, e `set ... &&`. Reexecutei `analyze` em `claude -p sim`, `--resume=a`, `--bare` e `export CLAUDE_CODE_SIMPLE=1; ...`: todos `approval: True`. Verifiquei que `CLAUDE_PRINT_BLOCKERS` contém todas as flags da Acceptance. Não há caso de teste dedicado para `--continue`, `-r`, `--fork-session`, `--from-pr`, `--setting-sources` e `--allow-dangerously-skip-permissions`. Eles estão no conjunto, que é testado por pertinência, então é ressalva de cobertura e não falha.
3. Testes atuais seguem verdes: `evidence/checks.txt` registra `1292 passed in 128.62s`. Reexecutei `tests_python/test_agent_autonomy.py`: `167 passed`.

### Cenário da spec

`SCN-AUTONOMY-CHAT-APPROVAL` (delta `specs/agent-autonomy.delta.yaml`, then[2]) descreve a regra nova e bate com o código. A rastreabilidade liga o cenário a `evidence/checks.txt` e ao ADR-0063 (`traceability.yaml`). As tarefas `TASK-HOOK` e `TASK-DOCS` estão `done` e os caminhos listados existem.

### Documentação e artefatos

- ADR-0063 existe, numeração sequencial depois da 0062, e emenda a ADR-0037. Registra decisão, alternativas, risco residual (`-pc`) e rollback.
- `CHANGELOG.md` tem entrada em "Alterado". `docs/claude-code.md` (linha 79) atualizado.
- `.aifw/specs/current/agent-autonomy.yaml` ainda tem o texto antigo; é o esperado, porque o delta só é fundido ao arquivar a mudança.
- Não achei outra doc ativa que afirme que todo `claude -p` é negado. Os outros achados são ADRs históricos (0035, 0037) e entradas antigas do CHANGELOG.

### Eixo Standards (smells, juízo)

- O código segue o estilo do arquivo (constante em maiúsculas com comentário de por quê, `# fmt: skip` no conjunto, docstrings curtas). Sem violação de padrão documentado.
- Smell leve 1: `design.md` promete "uma constante com a lista, uma linha na condição", mas a implementação evoluiu para três pontos (`forges_prompt`, marca `chrome_print` em `segment_requests` e busca de `CLAUDE_SKIP_ENV` no comando inteiro em `analyze`). O ADR-0063 e o `design.md` não citam a checagem das variáveis no comando inteiro nem a marca `chrome_print`. Documentação defasada em relação ao código, sem efeito no comportamento.
- Smell leve 2: a marca `chrome_print` vaza como chave extra no dicionário do pedido, usada só em `analyze`. A rodada 3 confirmou que `hooks.py` e `indirect.py` não a leem.

### Ressalvas

1. As duas ressalvas da rodada 3 seguem abertas e fora deste diff: comando dentro de `( )`, `if/then`, `for/do` não é reconhecido como `claude` (problema antigo, vale card próprio), e falso positivo seguro quando `CLAUDE_CODE_SIMPLE` aparece em qualquer parte do comando.
2. Cobertura: sem teste dedicado para seis dos itens do conjunto (ver critério 2).
3. `design.md` e ADR-0063 não descrevem a checagem das variáveis no comando inteiro.
4. Risco residual já aceito e registrado: flags curtas combinadas (`-pc --chrome`) não são detectadas, e a sessão filha usa o navegador real da pessoa.

Resultado: aprovado com ressalvas
