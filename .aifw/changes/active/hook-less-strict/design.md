# Design: Hook com menos bloqueios por engano em três regras

## Context

- `hook_control.writing_text` devolve o segmento inteiro de um comando que escreve, mais atribuições, laços e o pipe inteiro. `control_target` procura nele os nomes do núcleo. Por isso `for f in change.yaml ...`, `f=.claude/settings...`, a origem de um `cp`, o texto de um `printf` e `--exclude-dir=.git` negam.
- `shell.inline_script` marca aprovação quando o código contém `aifw` e casa com `APPROVAL_CODE` ou `FORGES`, mesmo dentro de string. Das recusas gravadas que seguem negadas e tiveram o código examinado, nenhuma chama uma função de aprovação.
- `hook_roles.reviewer_change` nega qualquer escrita conhecida, sem olhar onde ela cai, e nega código que só cita rede.

## Approach

1. `hook_control`: `writing_text` passa a devolver só destinos. Para cada segmento que escreve:
   - alvos de redirecionamento;
   - argumentos de arquivo: último de `cp`, `Copy-Item`, `install` e `ln`; todos em `mv`, `rm`, `touch`, `mkdir`, `tee`, `truncate`, `chmod`; em `sed -i`, tudo menos o script; nada de `printf` e `echo`;
   - escritor fora dessa lista conta inteiro, como hoje;
   - atribuição, lista de laço ou variável de `while read` entra só quando a variável aparece num destino; pipe entra quando o segmento que escreve lê os nomes da entrada (`xargs`), sem as opções e o padrão de `grep`, `rg` e `find`.
   - Cópia com parênteses ou comando embutido e comando ilegível contam inteiros, como hoje (decisão do usuário em 26/12, depois da rodada 3).
2. `shell`: `inline_script` troca as duas buscas por texto por uma leitura com `ast`. Só uma chamada a `approve_*`, `record_chat_approval` ou `apply_human_decision` em código que cita `aifw` marca aprovação. Código que não compila e JavaScript não marcam. Saem `APPROVAL_CODE` e `FORGES`. `forges_prompt` e a detecção de `aifw spec approve` direto não mudam.
3. `hook_roles`: a escrita de arquivo de um revisor é negada quando um destino, resolvido a partir da pasta do `cd` (`shell.join_dir`), cai no projeto. Reusa os destinos do passo 1. `git` local é negado na pasta do projeto, exceto `fetch`. `external-write` com `code=True` segue. O resto da lista negada fica.
4. Conferência no fim: `revisao.md` manda a sessão principal guardar `git status --porcelain` e o hash de `git diff HEAD` antes de cada revisor e comparar depois. Mudança fora do `independent-review.md` e de `evidence/` invalida a revisão e vai à pessoa. É instrução da skill, não trava do hook.
5. Textos: as quatro definições de revisor, `revisao.md`, `SKILL.md`, `docs/claude-code.md`, CHANGELOG e `docs/migrations.md`.

## Decisions

- ADR-0096, que altera ADR-0037, ADR-0038, ADR-0054 e ADR-0063 nos pontos acima.
- Sem opção nova no `permissions.yaml`: ninguém pediu escolher entre a regra antiga e a nova.
- Sem evento `SubagentStop`: exigiria mexer no `.claude/settings.json` de cada projeto. Fica para quando a instrução falhar na prática.

## Risks and rollback

- Um script pode montar uma mensagem falsa e gravar um "sim" sem o hook ver. O usuário foi avisado em 25/12. O CLI continua recusando aprovação fora do terminal da pessoa, e o comando direto do hook segue negado.
- Um revisor pode alterar o projeto por um destino que o hook não resolve. Isso é visto depois, pela comparação, não impedido.
- Um escritor da lista com sintaxe incomum pode esconder um destino. Os testes de escrita real cobrem as formas conhecidas.
- Rollback: reverter o PR. Não há dado nem configuração a migrar.
