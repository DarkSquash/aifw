# Comparação com a main

`python scripts/compare_hook.py --extra <410 comandos montados para esta mudança>`, base `origin/main` a657e1e, 19.234 comandos do histórico e dos casos extras.

- Sessão: 102 mais livres, 217 mais rígidos. Revisor: 10 mais livres, 59 mais rígidos.
- `deny` para livre na sessão: nenhum.
- `ask` para livre: escrita externa e publicação (itens 1 e 3), citação de arquivo de segredo sem envio e chave que só autentica a conexão (item 6), citação de SQL em programa que não o executa e `rsync` que não apaga a raiz, `.aifw` ou `.claude`. Só 5 dos 102 vêm do histórico.
- Revisor mais livre: só citação de SQL (`grep`, `sed -n`, `jq`, `xargs grep`, texto de issue).
- Livre para `deny`: exclusão em banco remoto, `DROP`/`TRUNCATE` e apagar banco em qualquer lugar, `mkfs.*` e segredo enviado para fora.

As rodadas anteriores da comparação e da revisão mostraram liberações fora do plano (`rsync` que apaga `.aifw`, `DROP` em `python -c`, exclusão por `ssh` com heredoc, `git add .env` com `git push`, `gh release delete`), todas corrigidas e cobertas em `tests_python/test_no_prompts.py`.
