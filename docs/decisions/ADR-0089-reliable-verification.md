# ADR-0089: Só teste que terminou bem conta como verificação

- Status: accepted; a gravação pelo `validate` num projeto sem o gate `tests` foi revista pelo [ADR-0106](ADR-0106-suite-only-in-ci.md)
- Date: 2026-12-24
- Impact: L2
- Change: `verification-reliability`, PRAC-55
- Emenda: [ADR-0074](ADR-0074-audit-hook-reliability.md), na contagem de verificações

## Contexto

A auditoria PRAC-50 reproduziu falhas no aviso de código não verificado:

- um `pytest` lançado em segundo plano, que saiu com código 5, ficou `ok: true` no log: a resposta do PostToolUse chega no lançamento, sem código de saída, e o hook não dispara de novo quando o processo termina;
- o Stop cobrou `tests_python/test_project_work_rules.py`, que só tinha vindo da `main`;
- `pytest --version` e `aifw validate --level L0` contavam como teste, e executores comuns, como `python -m unittest` e `vitest`, não contavam;
- com o log travado por outro processo, a leitura falhava na hora.

## Decisão

1. Teste lançado em segundo plano (`run_in_background` ou `backgroundTaskId` na resposta) grava `ok: null` e `background: true`, sem baseline. A mensagem do Stop explica.
2. `aifw validate` terminado sem bloqueio, com nível acima de L0, grava a própria verificação no log da sessão de `CLAUDE_CODE_SESSION_ID`, com o estado do código de quando começou. O PostToolUse de um `validate` em primeiro plano repete essa baseline; se a linha junta outro teste, usa a do fim. Sem a variável, sem log da sessão ou com erro ao gravar, o comando não muda. Falha não é gravada: duas seguidas fariam o gate `session-conformance` reprovar o `validate` seguinte.
3. O que conta como teste fica em `verifies`, usada só pelo log; `is_test`, que também decide permissões, não mudou. Contam os executores anteriores e `unittest`, `vitest`, `jest`, `mocha`, `playwright test`, `tox`, `nox`, `bun test`, `deno test`, `make test` e scripts `test:*`, também por `npx`, `pnpx` e `bunx`. Não contam ajuda, versão (também `-v` em `vitest`, `jest`, `make`, `mvn` e `gradle`), listagem de testes, execução simulada (`make -n`, `gradle --dry-run`) e `aifw validate` no nível L0, pelo `--level` ou pela mudança do `--change`. Uma linha com `validate` de mudança L0 não conta, mesmo junto de outro teste.
4. Arquivo que só aparece no diff de commits, limpo na árvore, igual ao de `refs/remotes/origin/HEAD` e sem commit próprio que o toque (`<baseline>...HEAD`, fora de `origin/HEAD`, o que inclui o commit trocado por `amend`, `reset` ou `rebase`), não é cobrado. Voltar um arquivo ao conteúdo da branch padrão, ou apagar num commit um arquivo que só a branch tinha, continua cobrado. A comparação não usa o upstream da branch de trabalho: enviar código próprio sem testar não o libera.
5. A leitura do log espera a trava de outro processo por até 1 s, como a gravação.

Alternativa descartada: ler o arquivo de saída do Claude Code para saber o resultado de um teste em segundo plano. O formato dele não é contrato.

## Consequências

- `pytest` avulso em segundo plano não conta: rode em primeiro plano ou use `aifw validate`.
- Sem `origin/HEAD`, o código que veio de um pull continua cobrado, como antes.
- Commit próprio enviado direto à branch padrão é liberado, porque passa a fazer parte de `origin/HEAD`.
- Depois de sair de uma branch com commits próprios fora de `origin/HEAD` (troca de branch, ou squash merge seguido de pull na padrão), os arquivos deles que mudaram são cobrados.
- `pytest && aifw validate --change <L0>` não conta: rode o `pytest` sozinho.
- O que só um commit de merge fez (uma resolução que ficou igual à branch padrão) não é cobrado.
- Sem git, o Stop vale pela ordem no log: a entrada do `validate` libera também o que foi editado durante a execução.
- Um alvo `make test` ou um script `test:*` vazio conta, como um `npm test` vazio.
- A lista de opções de listagem é fixa; uma opção fora dela ainda conta como teste.
- `mvn -V` mostra a versão e roda os testes, então `-V` não exclui o `mvn`.
- Projetos já habilitados precisam atualizar o `aifw` (`uv tool install --force .`) e rodar `aifw claude enable`.

## Reversão

Reverter o commit, reinstalar e rodar `aifw claude enable`. Não há migração de dados; a versão antiga lê a entrada do `validate` como verificação comum.
