# Proposal — Cortes nos testes do hook e em duas opções sem uso

## Intent

Reduzir as linhas do hook e dos testes dele sem enfraquecer nenhuma regra em uso (PRAC-67). O levantamento, feito em 2ee4d0c, mostrou que a sobra está nos testes e que o hook não tem código morto.

## Scope

1. `tests_python/fixtures/legacy-parity.json` passa a ter um caso por linha, com o mesmo conteúdo.
2. Testes que têm a mesma verificação e só mudam a tabela de comandos viram um só, dentro do mesmo arquivo: `test_hook_acts.py`, `test_ask_only_what_matters.py`, `test_hook_protections.py`, `test_indirect_code.py`, `test_fewer_prompts.py` e `test_shell.py`. A origem de cada grupo (rodada, recusa) fica como comentário na tabela.
3. Saem 18 casos escritos duas vezes, cujo gêmeo continua (lista em `design.md`), e as cópias da função auxiliar `pre`.
4. Sai do hook a opção `changeScope: ask`. A chave continua aceita no `permissions.yaml` e é ignorada.
5. Sai do hook o aviso de script alterado no mesmo comando (`rewritten`, `files_run` e `harmless_writer`, em `indirect.py`).
6. Sai a opção `opaqueCode`: código que o hook não lê (`eval`, `python -c`, scripts) roda sempre sem pedir. A chave continua aceita e é ignorada; um projeto com `ask`, ou sem a chave, passa a valer como `allow`.
7. Saem os detectores que só serviam para marcar um comando como ilegível: variáveis de ambiente e configurações do git que rodam outro programa, e `script-shell`. O comando que vem com elas passa a ser julgado pelo que é: `PAGER=x gh pr merge 1` e `git -c core.hooksPath=x push origin main`, que hoje rodam sem pedir, passam a pedir. `env -S` fica como está: a marca dele nega a linha que cita o núcleo fixo, e a revisão mostrou que tirá-la ou ler o texto dele abria outros casos.
8. Entram quatro casos de teste para o deploy por `terraform`, `kubectl`, `helm` e `gcloud`, que hoje nenhum teste cobre.

## Non-goals

- Mexer nas regras de push, segredos, deploy, `make`, `npx` e localhost.
- Unir os dois leitores de `cd` e variáveis (`reading_requests` e `shell_items`).
- Mover testes entre arquivos, salvo o auxiliar `add_change` e os casos de `paths` de `test_approved_scope.py`.

## Acceptance

- O conteúdo lido de `legacy-parity.json` é igual ao de antes.
- Nos arquivos de teste juntados, o conjunto de comandos com a decisão esperada é o mesmo de antes, menos os 18 repetidos listados e os casos das duas opções removidas.
- Com a política padrão, a decisão do hook é a mesma da `main` nos comandos do histórico, nos que ele barrou e nos dos testes, salvo os do item 7 que passam a pedir. Nesses comandos, nenhuma decisão fica mais livre. Fora deles, fica mais livre só a leitura que traz um comando dentro de uma configuração (`git -c core.fsmonitor='rm ...' status`, `GIT_EXTERNAL_DIFF=./x.sh git diff`): deixa de ser negada quando o valor cita o núcleo fixo e de pedir durante um impasse aberto (risco aceito no ADR-0103).
- Um `permissions.yaml` com `opaqueCode: ask` ou `allow`, ou sem a chave, é válido, e `eval "$X"` roda sem pedir nos três.
- Rede citada em código segue negada com dados `confidential` ou `restricted` e com escrita externa `denied`.
- Um `permissions.yaml` com `changeScope: ask`, `allow` ou `off` continua válido, e a edição fora do plano não pede.
- Script que ainda não existe continua ilegível para o hook.
- A orquestração continua negando a edição da sessão principal, inclusive com `tasks.yaml` ilegível.
- A suíte inteira, o lint e os gates passam.
