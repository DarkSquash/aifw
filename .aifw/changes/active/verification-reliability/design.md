# Design — Verificação confiável

## Context

`hook_session.record` marca `ok` pela resposta do PostToolUse. Num comando em segundo plano essa resposta chega no lançamento, sem código de saída. O PostToolUse não dispara de novo quando o processo termina.

## Approach

1. **Segundo plano** (`hook_session.record`): com `run_in_background` verdadeiro na entrada ou `backgroundTaskId` na resposta, uma verificação grava `ok: None` e `background: true`, sem baseline. A mensagem do Stop explica o motivo, como já faz com `masked`.
2. **`aifw validate` grava o próprio resultado** (`cli.py`, função em `hook_session`): antes dos gates, guarda `baseline(root)`; ao terminar com `pass` ou `warning` e nível diferente de L0, acrescenta ao log de `CLAUDE_CODE_SESSION_ID` uma entrada `verification: true, ok: true` com a baseline do início. Sem a variável, sem log dessa sessão ou com erro ao gravar, nada muda na saída nem no código do comando. Falha não é gravada: duas falhas seguidas fariam o gate `session-conformance` reprovar o `validate` seguinte.
3. **O que é teste** (`shell.py`): uma função nova, `verifies(words)`, usada só por `runs_tests` e `verification_visible`. `is_test` fica como está, porque também decide permissões. `verifies` aceita os executores atuais e os novos, inclusive por `npx`, `pnpx` e `bunx`, e recusa `--help`, `-h`, `--version`, `-V`, `--collect-only`, `--co`, `--fixtures`, `--markers` e `aifw validate --level L0`. Por executor, também recusa a versão (`-v` em `vitest`, `jest`, `make`, `mvn` e `gradle`; `mvn -V` segue contando), a listagem (`--list`, `vitest list`, `tox -l` e afins) e a execução simulada (`make -n`, `gradle --dry-run`). Uma linha com `aifw validate` de mudança L0 não conta, mesmo junto de outro teste.
4. **Código vindo da branch padrão** (`hook_session.stop`): um arquivo que só aparece no diff de commits, está limpo na árvore, é igual ao de `refs/remotes/origin/HEAD` e não foi tocado por commit próprio (`<baseline>...HEAD` fora de `origin/HEAD`) sai da lista. A comparação é só com a branch padrão, não com o upstream da branch de trabalho: enviar código próprio sem testar não o libera. Sem `origin/HEAD`, a regra fica como hoje.
5. **Log travado** (`common.read_jsonl`): repete a leitura em `PermissionError` por até 1 s, o mesmo limite da gravação; depois disso o erro sobe como hoje.

## Decisions

- ADR-0089, que emenda o ADR-0074 na contagem de verificações.
- Só `aifw validate` se registra sozinho: um `pytest` avulso em segundo plano exigiria ler o arquivo de saída do Claude Code, cujo formato não é contrato.

## Risks and rollback

- Quem roda testes só em segundo plano passa a ver o aviso. É o comportamento pretendido, e a mensagem diz a saída.
- Um executor a mais reconhecido pode contar um alvo `make test` vazio; o risco é o mesmo de um `npm test` vazio hoje.
- Rollback: reverter o commit do PR. Não há migração de dados; entradas novas do log são ignoradas pela versão antiga, salvo a do `validate`, que ela lê como verificação comum.
