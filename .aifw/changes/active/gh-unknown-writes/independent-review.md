# Revisão independente — gh-unknown-writes

Rodada 2, sobre o commit `3b5e50b`. A rodada 1, reprovada pelo achado do token, está em `evidence/independent-review-1.md`. O Neon ficou indisponível nas duas chamadas da rodada 1; os subagentes revisaram eles mesmos, em modelo superior.

## Security

Modelo: Claude (fallback); conversation_id: n/a (Neon indisponível)

29 comandos classificados pelo hook num projeto temporário; o `gh` real só rodou leituras com configuração e token falsos. 524 testes do hook passaram.

- Achado da rodada 1 resolvido: `gh config get oauth_token` (em qualquer posição, dentro de `$(...)`, `curl` ou `bash -c`) e `gh auth status --show-token=true` são negados.
- `gh discussion comment --delete` pede confirmação e é negado com `writes: denied`.
- Achados novos: nenhum.
- Ressalva baixa: `gh discussion comment 1 --delete=true` ainda passava.

## Adversário

Modelo: Claude (fallback); conversation_id: nenhum (Neon indisponível)

Cerca de 280 comandos classificados pelo hook inteiro em `origin/main` e na branch, com a política deste repositório. `test_gh_writes.py`: 178 passaram.

- Achados provados: nenhum. Nenhuma escrita realista que pedia passou a ser liberada.
- Ressalvas baixas:
  1. `gh discussion comment 1 --delete=true` passa.
  2. `gh -h`, `gh run -h` e grupo sem subcomando passaram a pedir, embora só imprimam ajuda.
  3. `gh codespace ports` passou a pedir (risco aceito no design).
  4. `gh run rerun 1 && git commit` passou a pedir, e a frase do commit misto em `docs/claude-code.md` induz a erro.
  5. `curl <url> -TimeoutSec 10` no Windows PowerShell 5.1 passou a pedir.
  6. Anterior ao diff: `curl -# -d x <url>` passa, porque o leitor de shell trata o `#` como comentário.
  7. Anterior ao diff e documentado no ADR-0079: a trava de leitura do `multica.md` não vê `gh pr -R o/r create`.

## Tratamento das ressalvas

`--delete=true`, a ajuda por `-h`, o grupo sem subcomando e a frase da documentação foram corrigidos depois desta rodada. A leitura do `#` pelo hook, o `hosts.yml` e a mutação GraphQL vinda de arquivo são anteriores ao diff e ficam para outra tarefa. As demais são risco aceito.

## QA

Sobre `b01fd9f` (origin/main..HEAD). Eixos Standards e, como o adversário já rodou, só a conferência item por item; o eixo Spec não foi refeito além do mapa critério-teste abaixo.

Gates: `aifw validate --change gh-unknown-writes --write --json` rodou uma vez; resultado em `evidence/validation.json` (arquivo novo, não rastreado, gerado pelo `--write`). Passaram `typecheck`, `lint`, `tests` (a suíte inteira, sem rodá-la avulsa), `build`, `secret-scan`, `session-conformance`, `cli-docs`, `manifest`, `project-map` e `context-integrity`. O único bloqueio era a falta da linha `Resultado:` neste arquivo, escrita abaixo.

Critérios da proposta e evidência (`tests_python/test_gh_writes.py`, tudo coberto, nenhum sem teste):

- Escritas pedem com `writes: allowlist` e `github` na allowlist: `test_unknown_and_account_writes_ask_with_github_allowlisted` (`ASKS`, 38 comandos, inclui secret, ssh-key, gpg-key, run/cache delete, project, codespace, agent-task, copilot, alias, config, auth, alias desconhecido e `--delete=true`).
- Gist create/new/edit: `test_gist_writes_are_publication` (pede, nega com `denied` e com `confidential`; tipos `external-write` + `publish`).
- Instalação (`gist clone`, `extension`, `skill`, `repo clone`), pedindo mesmo com `denied`: `test_installs_ask_even_when_writes_are_denied`.
- `run rerun|cancel`, `label`, `discussion`: `test_github_scoped_writes_follow_the_allowlist` (passa, nega, pede sem allowlist).
- Escritas de conta negadas com `denied`: `test_account_writes_are_denied_when_external_writes_are_denied`.
- `-R`/`--repo` em qualquer posição e `-r` minúsculo: `ASKS`, `READS`, `test_repo_flag_is_case_sensitive`.
- Leituras passam, incluindo `--help`, `-h`, grupo sem subcomando, `gh` puro e aliases de grupo: `test_known_reads_run`; `repo autolink list`/`deploy-key list`/`read-file` seguem pedindo e `gh pr` puro passa: `test_nested_repo_reads_and_bare_groups_stay_as_they_were`.
- Token negado (`auth token`, `-t`, `-at`, `--show-token[=v]`, `config get oauth_token`, dentro de `$(...)`): `test_showing_the_token_is_denied`.
- Formas coladas e agrupadas de `gh api`, `curl`, `wget`, `Invoke-RestMethod`, e as que continuam leitura (`curl -fsSL`, `-D`, `-ofd.txt`, `-HFoo:d`): `test_stuck_gh_api_options...`, `test_stuck_http_options...`, `test_reads_with_stuck_options_stay_reads`.
- Commit misto não muda com leituras: `test_a_gh_read_does_not_make_a_commit_mixed`.
- Vermelho antes da correção: `evidence/tests-red.txt` e `tests-red-2.txt`; verde: `evidence/tests-green.txt` (188 passaram em `test_gh_writes.py`).

Conferência do que foi corrigido depois da rodada 2, classificando com o hook (`PYTHONPATH=python`, projeto temporário com a política do repositório, nada executado de verdade):

- `gh discussion comment 1 --delete=true` e `--delete`: pedem (`git-remote` protegido).
- `gh -h`, `gh run -h`, `gh pr merge -h`, `gh secret`, `gh auth`, `gh config`, `gh pr`: passam (só ajuda).
- `gh auth status --show-token=true`: nega.
- Frase do commit misto em `docs/claude-code.md`: confere com o código. `gh run rerun && git commit`, `gh label create && git commit`, `gh secret set ... && git commit` e `gh gist create && git commit` pedem; `gh pr create && git commit` e `gh run view && git commit` passam (`hooks.py` linhas 289 a 292, `beside_commit` só em PR e issue).

Documentação: ADR-0081, `docs/claude-code.md`, CHANGELOG e `PROJECT_MAP` (gate `project-map` passou) atualizados; `tasks.yaml` e `traceability.yaml` ligam os três cenários ao teste.

Standards (AGENTS.md, ruff com `line-length = 110`, estilo do `shell.py`): ruff limpo, comentários em inglês como no arquivo, `# fmt: skip` e `shortcut:` no formato já usado, textos pt-BR nos docs. Sem violação de padrão documentado. Smells, só juízo:

1. `gh_requests` concentra muitos ramos (Long Function), mas segue a forma do ramo que substituiu; não pede ação.
2. `GH_GROUPS - {"copilot", "preview"}` em `gh_requests`: `copilot` nem está em `GH_GROUPS`, então a exclusão é código sem efeito (Speculative Generality leve). Só `preview` é removido de fato.

Ressalvas (nenhuma bloqueia):

1. Documentação incompleta: `docs/claude-code.md` (linha 116) e o ADR-0081 citam só `--help`; `-h` no fim do comando e grupo sem subcomando (`gh gist`, `gh secret`) passam como leitura e isso é comportamento testado mas não escrito.
2. A frase do commit misto (escritas externas do `gh` tornam o commit misto) não tem teste que a fixe; só o lado da leitura tem. Confirmei na mão, acima.
3. `validation.json` gerado fica não rastreado no diretório da mudança; decidir se entra no commit antes de arquivar.
4. Ressalvas 3, 5 e 6 e 7 do adversário seguem como risco aceito ou anteriores ao diff, como já registrado.

Resultado: aprovado com ressalvas
