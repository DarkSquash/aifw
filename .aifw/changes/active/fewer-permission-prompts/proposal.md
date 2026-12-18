# Proposal — Menos pedidos de permissão do hook

## Intent

Em 18/12 o hook do AIFW gerou 11 pedidos de permissão (7 de commit "misto", 3 de ssh no linucao, 2 de apagar arquivo do AIFW) e 10 bloqueios de revisor tentando gravar o pacote de revisão no temporário via Bash. A pessoa aprovou reduzir os três primeiros tipos evitáveis.

## Scope

- Commit na mesma linha de `git push`, `gh pr create/view` (leitura ou escrita externa) e `ruff check` sem `--fix` / `ruff format --check|--diff` deixa de ser "misto".
- ssh/scp/sftp/rsync para host listado em `spec.externalAllowlist` vira escrita nesse serviço; `linucao` entra na allowlist deste repo.
- Mensagem de negação do revisor e definições dos revisores orientam a usar a ferramenta Write para temporários fora do projeto (já liberado).
- Skill `aifw-workflow`: rodar o commit em chamada separada das escritas de arquivo.

## Non-goals

- Apagar arquivo do AIFW continua pedindo.
- Bash do revisor continua sem escrever (não há como saber o destino de `$VAR` com segurança).
- Commit ao lado de escrita local de arquivo continua pedindo (a checagem dos arquivos de controle lê o git status antes do comando).

## Acceptance

- SCN-HOOK-COMMIT-BESIDE-REMOTE, SCN-HOOK-SSH-ALLOWLIST e SCN-HOOK-REVIEWER-TEMP-GUIDE passam em teste.
- `pytest tests_python` sem regressão; `aifw validate --change fewer-permission-prompts` sem bloqueio.
