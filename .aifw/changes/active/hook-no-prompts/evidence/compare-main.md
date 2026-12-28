# Comparação com a main

`python scripts/compare_hook.py --extra <116 comandos montados para esta mudança>`, base `origin/main` 6e53fcc, 18.702 comandos do histórico e dos casos extras.

- Sessão: 27 mais livres, 84 mais rígidos. Revisor: 1 mais livre, 6 mais rígidos.
- `deny` para livre na sessão: nenhum.
- `ask` para livre: escrita externa (`curl -X POST`, `ssh`), publicação (`npm publish`, `docker push`, `twine upload`, `gh release create`, `make release`), citação de arquivo de segredo sem envio (`cp .env.example .env`, `source .env`, `echo .env >> .gitignore`, `docker run --env-file .env`, `curl -o .env`) e citação de SQL (`grep "DROP TABLE"`, `git commit -m "drop table a"`, `echo ... >> notes.md`). Só 2 dos 27 vêm do histórico.
- Revisor mais livre: `grep "DROP TABLE" x.sql`, uma leitura.
- Livre para `deny`: exclusão em banco remoto, `dropdb` local e segredo enviado para fora.

Uma rodada anterior mostrou três liberações fora do plano, corrigidas: `rsync` que apaga `.aifw`, `dropdb` local e `DROP` em `python -c`.
