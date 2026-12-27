# ADR-0054: Hook sem falsos positivos de arquivo de controle

- Status: aceita; alterado em parte pelo [ADR-0096](ADR-0096-hook-acts-not-mentions.md)
- Data: 2026-12-01
- Complementa: ADR-0037, ADR-0039

## Contexto

Das cerca de 26 confirmações aprovadas nas sessões do aifw desde 15/11, quase todas foram "changes the AIFW control file X" em comandos que não alteravam X. Para shell, `control_target` procurava o nome do arquivo de controle no texto inteiro do comando sempre que alguma parte dele escrevia: pegava o corpo de heredocs (proposal.md, corpo de PR, script `python - <<EOF`), a parte de leitura de um comando composto (`git checkout -b x && grep aifw.yaml`) e `git add <skill> && git commit`, cujo commit já tem checagem própria (`dirty_control`). Outras cerca de 10 vieram de editar arquivos de controle que estavam nos `paths` de uma mudança já aprovada (a skill, `aifw.yaml`).

## Decisão

1. Para shell, o hook tira os corpos dos heredocs (`split_heredocs`), quebra o comando em trechos (`segments`) e procura os controles só nos trechos em que `analyze` indica escrita e que não são `git add|commit|push|fetch`. O destino de um heredoc redirecionado fica no trecho e continua pego. Os padrões (`chang?.yaml`) e o `tasks.yaml` aprovado seguem a mesma regra. `git checkout`, `restore` e `reset` continuam contando. Um trecho que sem os redirecionamentos de saída não escreve é uma leitura, e dele só entram os alvos dos redirecionamentos (`git diff -- aifw.yaml > x.diff` não pede, `cat a > aifw.yaml` pede). O pipeline inteiro entra quando um trecho que escreve recebe a entrada do pipe (não é o primeiro), salvo `tee`, `Out-File`, `Set-Content`, `Add-Content` e `Tee-Object` com caminho explícito (aí só o caminho conta); um bloco (`{ ...; }`, `( ... )`, laço, `ForEach-Object`) que recebe o pipe alimenta os trechos seguintes; e as atribuições de variável entram quando algo escreve.
2. Com uma mudança aprovada ativa, um arquivo de controle coberto pelos `paths` do `tasks.yaml` dela não pede confirmação, na edição e no shell, e `dirty_control` ignora arquivos alterados cobertos por eles. Ficam de fora o núcleo fixo `HARD_CONTROL` (`.git/`, `.husky/`, `change.yaml`, `approval.md`, `.aifw/runs/`, `.aifw/impasses/`, `.claude/settings*`, `evidence/validation.json`) e a ampliação dos `paths` do `tasks.yaml` aprovado (ADR-0039). No shell, o plano só libera o arquivo de fato citado: cada palavra do texto que escreve e contém o controle precisa estar coberta pelos `paths` (glob ou nenhuma palavra concreta não libera), e `dirty_control` também não libera o núcleo fixo.
3. Uma pasta citada sem a barra final (`rm -rf .aifw/impasses`) conta como a pasta.

## Consequências

- Um script de heredoc num interpretador (`python - <<EOF`) deixa de ser lido para arquivos de controle: é código opaco (ADR-0037), igual a `python arquivo.py`. O hook protege contra engano, não contra contorno deliberado.
- Um plano aprovado com `aifw.yaml` nos `paths` deixa o agente editá-lo sem perguntar: a pessoa aprovou o plano com esses `paths`.
- O núcleo fixo não sai nem com o plano: aprovações, registros do hook, impasses, settings do Claude Code e o git mudam as próprias regras do hook.
- Sem flag nova na política: o comportamento muda para todos os projetos.
- Risco: um trecho que escreve mas que o analisador marca sem `mutation` deixa de ser pego; os testes de escrita real cobrem `sed -i`, redirecionamento, `rm`, `cp` e `git checkout`.

## Rollback

Reverter a mudança.
