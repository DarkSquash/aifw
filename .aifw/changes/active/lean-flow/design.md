# Design — Fluxo mais leve: executor, testes em paralelo, falso alarme e CI

## Context

O executor herda todas as ferramentas da sessão e começa com cerca de 66 mil tokens; o `aifw-qa`, com lista limitada, com 26 mil. A suíte leva cerca de 4,5 min em série e levou 2 min dividida em seis processos no mesmo PC. `NETWORK`, em `python/aifw/shell.py`, procura nomes de bibliotecas no texto inteiro do script. A CI dispara em `push` e em `pull_request`.

## Approach

1. Acrescentar `tools:` aos dois templates em `templates/claude/agents/`; `aifw claude enable` gera as cópias.
2. Acrescentar `pytest-xdist` ao extra `dev` e ao `uv.lock`, e `-n auto` ao comando do gate `tests` e da CI. Fora do `addopts`, para o pytest avulso continuar funcionando sem o pacote. Teste que dependa de ordem ou de estado compartilhado é corrigido, não excluído.
3. Em `inline_script`, para Python, ler o código com `ast` e aplicar `NETWORK` só aos módulos importados e aos nomes usados. Se o código não puder ser lido, ou se `RUNS_PROGRAMS` casar, vale a busca no texto inteiro, como hoje.
4. Em `.github/workflows/ci.yml`, limitar `push` à `main`; `pull_request` fica como está.

## Decisions

- ADR novo, com o próximo número livre na `main` ao começar.
- Um PR só, depois das PRAC-30, PRAC-33 e PRAC-34, que mexem no hook. A implementação parte da `main` já com elas.
- O executor perde os conectores MCP. Tarefa que precise de um fica com o agente principal ou com o subagente `aifw-tester`, no caso de tela.

- `aifw claude enable` regerou `.claude/settings.json`: o matcher do hook passa a cobrir `Monitor`, como o template já pedia, e o executor agora declara essa ferramenta. O mesmo comando acrescentou `.claude/settings.local.json` ao `.gitignore`.
- O classificador deriva L3 dos caminhos `.aifw/gates.yaml` (só o comando do gate `tests` muda) e aponta `ci.yml` como produção. A mudança foi aprovada e declarada como L2; pela dúvida de nível, o merge fica com a pessoa.

## Risks and rollback

- Executor sem uma ferramenta de que precise: acrescentar o nome à lista.
- Teste intermitente em paralelo: voltar o gate e a CI ao comando em série.
- Hook mais frouxo: só texto e comentário deixam de contar; import e uso continuam pedindo.
- Branch sem PR deixa de ter CI até o PR abrir.
- Rollback: `git revert` do commit de squash e `aifw claude enable`.
