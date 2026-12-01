# Design — Hook sem falsos positivos de arquivo de controle

## Context

Das ~26 confirmações que a pessoa aprovou nas sessões do aifw desde 15/11, quase todas foram "changes the AIFW control file X" em comandos que não alteram X. `control_target`, para shell, procura o nome do arquivo de controle no texto inteiro do comando sempre que alguma parte dele escreve. Pega o corpo de heredocs (proposal.md, corpo de PR, script `python - <<EOF`), a parte de leitura de um comando composto (`git checkout -b x && grep aifw.yaml`) e `git add <skill> && git commit`. O commit já tem checagem própria (`dirty_control`). Outra ~10 vieram de editar arquivos de controle que estavam nos paths de uma mudança já aprovada (skill, aifw.yaml).

## Approach

1. Shell (`control_target`, ramo `SHELL_TOOLS`): tirar os corpos dos heredocs com `shell.split_heredocs`, quebrar em trechos com `shell.segments` (e as linhas lógicas) e só procurar os controles nos trechos em que `analyze(trecho)` tem `mutation` verdadeiro e que não são `git add|commit|push|fetch` (destes, só os alvos de redirecionamento contam). O destino de um heredoc redirecionado (`cat > .aifw/runs/x <<EOF`) fica no trecho, então continua pego. Um trecho que, sem os redirecionamentos de saída, não escreve é uma leitura: dele entram só os alvos dos redirecionamentos (`git diff -- aifw.yaml > x.diff` não pede; `cat a > aifw.yaml` pede); um trecho que escreve entra inteiro. O pipeline inteiro entra quando um trecho que escreve recebe a entrada do pipe (não é o primeiro), salvo `tee`/`Out-File`/`Set-Content`/`Add-Content`/`Tee-Object` com caminho explícito (aí só o caminho conta); um bloco que recebe o pipe (`{ ...; }`, `( ... )`, laço, `ForEach-Object`, `%`, `Where-Object`) alimenta os trechos seguintes. Os padrões (`PATTERN_WORD`) seguem a mesma regra: só nos trechos que escrevem. `tasks.yaml` aprovado: mesma regra.
2. Plano aprovado: em `control_target` (edição) e no ramo shell, um controle encontrado que esteja coberto por `in_paths` dos paths de `approved_plans(root)` sai da lista, exceto o núcleo fixo `HARD_CONTROL = (".git/", ".husky/", "change.yaml", "approval.md", ".aifw/runs/", ".aifw/impasses/", ".claude/settings", "evidence/validation.json")` e a ampliação do tasks.yaml aprovado. Para shell, o controle só conta como planejado quando todas as palavras do texto que escreve que o citam são caminhos concretos (sem glob nem variável) cobertos pelos paths. Em `dirty_control`, um arquivo alterado coberto pelos paths aprovados não conta, salvo o núcleo fixo.
3. Testes em `tests_python/test_hooks.py` para SCN-HOOK-CONTROL-FALSE-POSITIVES, SCN-HOOK-CONTROL-REAL-WRITES e SCN-HOOK-CONTROL-PLANNED; a suíte inteira continua verde.

## Decisions

- Heredoc que alimenta um interpretador (`python - <<EOF`) deixa de ser lido para arquivos de controle: é código opaco (ADR-0037) e `python arquivo.py` já não era lido assim. O hook protege contra engano, não contra contorno deliberado.
- O núcleo fixo não sai nem com o plano: aprovações, registros do hook, impasses, settings do Claude Code e o git mudam as próprias regras do hook.
- Sem flag nova na política: o comportamento muda para todos os projetos.

## Risks and rollback

- Um trecho que escreve mas que o analisador marca sem `mutation` deixaria de ser pego; os testes de escrita real cobrem sed -i, redirecionamento, rm, cp e mv.
- Um plano aprovado com `aifw.yaml` nos paths deixa o agente editá-lo sem perguntar: a pessoa aprovou esse plano com esses paths.
- Rollback: reverter o commit.
