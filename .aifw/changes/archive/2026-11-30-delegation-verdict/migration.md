# Migration — Veredito do avaliador em toda tarefa e na delegação

Sem migração de dados. Novo arquivo de estado local `.aifw/runs/verdicts/<sessão>.json`, já coberto por `.aifw/runs/` no `.gitignore`. Uma sessão aberta antes da atualização, sem veredito gravado, é negada na próxima delegação e roda `aifw change assess --task "..." --diff` uma vez. Depois do merge: `git pull`, `uv tool install --force .` e `aifw claude enable`.

## Rollback

Reverter o commit.
