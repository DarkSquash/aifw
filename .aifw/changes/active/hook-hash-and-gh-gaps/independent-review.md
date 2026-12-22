# Revisão independente

Rodadas 1 e 2 reprovadas e corrigidas: `evidence/independent-review-1.md` e `evidence/independent-review-2.md`. Neon indisponível (`agy` sem resposta); revisão feita pelo Claude (fallback).

## Security

Rodada 3. S4, S5 e S6 fechados, conferidos pela decisão do hook; S1, S2 e S3 seguem fechados. 8.910 combinações de `#`, aspas, substituições e comandos sensíveis contra o código da main: nenhuma perdeu pedido além de leitura, `mutation`, `approval`, `forges`, `destructive`, passo de leitura obrigatória ou arquivo de controle. Não há achado provado.

Ressalvas: `runs_tests` e `verification_visible` usam só a leitura do bash (não muda decisão de permissão); com o novo `destructive`, exclusão junto de código ilegível fica mais rígida durante um impasse.

## Adversário

Rodada 3. A e B fechados. Oito consultas GraphQL comuns têm a mesma classificação da main; 300 combinações sem perda de pedido; script de 1.500 linhas com `#` em 0,37 s (0,23 s na main). Não há achado provado.

Ressalvas: o novo `destructive` vale também para comandos sem `#` durante um impasse (`eval "$X"; rm -rf build` passa a ser negado); pediu uma linha no ADR e no CHANGELOG, acrescentada antes do QA.

## QA

Perfil de revisão: completo. Eixo Standards; o Spec foi do adversário.

Critérios da proposta:

- Cada exemplo da PRAC-39 pede ou é negado, com teste: `tests_python/test_hook_gaps.py` (`ASK`, `DENY`, `test_read_tool_on_hosts_yml_is_denied`); `evidence/before-fix.txt` mostra 19 falhas antes do conserto.
- `ls # nota` segue ignorando o comentário, também depois de `;`: `RUN` (`ls # gh pr merge 1`, `ls;# gh pr merge 1`, `ls # don't`).
- GraphQL escrito no comando segue livre, com variáveis (`-F o=x`): vários casos em `RUN` (`SCN-HOOK-GRAPHQL-INLINE`).
- `gh --help`, `gh pr merge -h`, `gh gist create --help` seguem livres: `RUN`; `gh land -h` e `gh land --help` pedem: `ASK`.
- Comparação em lote com o `shell.py` da main: `evidence/compare-main.txt` (17.781 comandos, 0 perderam pedido além de leitura, destructive ou passo obrigatório; 13 mudaram uma palavra do texto de controle, 12 só pelo `_` antes do `#`).
- `aifw spec validate` e `aifw spec analyze hook-hash-and-gh-gaps`: `pass: true`, sem achados. `traceability.yaml` liga os quatro REQ e os cinco SCN a `tests_python/test_hook_gaps.py`.

Documentação e derivados:

- ADR-0084 bate com o código (`readings`, `glue_hash`/`split_embedded`, `SECRET_FILE`, `graphql_visible`, `GH_KNOWN`) e lista as limitações conhecidas. ADR-0082 ganhou a linha `Emenda`. `docs/claude-code.md` (lista de segredos, leitura do `#`, ajuda do `gh`, GraphQL) e `CHANGELOG.md` (com o `destructive` do impasse) estão de acordo. O `hook_control.writing_text` usa as duas leituras, como o ADR descreve.
- Textos velhos: o ADR-0082 mantém a regra antiga do `-h` no corpo, coberta pela emenda do cabeçalho (ADR é histórico); a entrada antiga do CHANGELOG sobre `gh api graphql` é histórica. Nenhum outro texto vivo cita a regra antiga.

Standards (sem `CODING_STANDARDS.md` nem `CONTRIBUTING.md`; vale o `AGENTS.md`, sem regra de código): sem violação. Smells, só juízo:

- `GH_KNOWN` é montado em dois passos (`=` e `|=`) sem motivo visível: poderia ser um conjunto só.
- `Lexer.commenters` como `property` com setter que descarta o valor é um truque para vencer o `__init__` do `shlex`; o docstring explica.
- `tasks.yaml` (TASK-DOCS) lista `PROJECT_MAP.md` e `.aifw/catalog.yaml` em `paths`, e o diff não os toca; o gate `project-map` passou ("PROJECT_MAP is current"), então nada faltou regenerar.

Gates: `aifw validate --change hook-hash-and-gh-gaps --json` (2026-12-22T23:49Z) devolveu `status: pass`, sem blockers nem warnings: build, cli-docs, context-integrity, independent-review, lint, manifest, project-map, secret-scan, session-conformance, tests e typecheck passaram. O hook negou a este revisor gravar `evidence/validate.txt`, então a saída fica só nesta seção. Não foi possível rodar `ruff` avulso (não está no PATH); o gate `lint` cobre.

Resultado: aprovado com ressalvas
