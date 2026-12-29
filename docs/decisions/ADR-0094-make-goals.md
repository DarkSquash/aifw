# ADR-0094: `make` julgado pelo nome do alvo

- Status: accepted; `MAKEFLAGS=...` ou `ENV=...` antes de `make` deixou de contar como código opaco pelo [ADR-0105](ADR-0105-drop-opaque-and-scope-options.md), e valem só os alvos; alvo de publicação passou a seguir `externalServices.writes` (`allowlist` roda), e alvo de deploy segue `productionDeployment`, pelo [ADR-0108](ADR-0108-hook-allows-or-denies.md)
- Date: 2026-12-25
- Impact: L2
- Change: `hook-make-allow`, PRAC-56
- Altera: ADR-0034 (leitura do Makefile)

## Contexto

O ADR-0034 fazia o hook ler o Makefile, expandir variáveis, seguir pré-requisitos e julgar as receitas. O leitor custava cerca de 270 linhas no núcleo do hook, mais os testes, e não se achou uso real de `make` nas sessões. Em 2026-12-24 o usuário escolheu que `make` rode sem pedir, exceto alvos de publicação e deploy.

## Decisão

- `make`, `gmake` e `mingw32-make` são julgados só pelo nome dos alvos na linha de comando, sem diferenciar maiúsculas. O Makefile não é lido.
- Alvo com `deploy` em qualquer parte, ou `destroy` como palavra, é deploy de produção. Alvo com `publish` em qualquer parte, ou `release`, `push` ou `upload` como palavra, é publicação. Palavra é o trecho cercado por não letras (`docker-push` conta, `pushd` não).
- Valor de `-C`, `-f`, `-I`, `-o`, `-W` e `-E` (sozinhas ou no fim de um grupo de opções sem valor) e das formas longas, inteiras ou abreviadas, `VAR=valor` e redirecionamento com o destino não são alvos.
- Os dois tipos se somam: `make deploy publish` é deploy de produção e publicação.
- Os outros alvos, e `make` sem alvo, rodam sem pedir, também dentro de script ou de `package.json`.
- Variável como `MAKEFLAGS=...` ou `ENV=...` antes de `make` segue como código opaco, pela regra geral, e os alvos também são julgados.
- Sai o leitor de Makefile de `indirect.py`, e saem de `shell.py` os restos de `assess verdict` (ADR-0088).

## Riscos aceitos

- Uma receita com outro nome que faça push na branch padrão ou publique passa sem pedir, inclusive o alvo padrão de `make` sem alvo.
- O que o hook negava dentro de uma receita (mostrar segredo, aprovar no lugar da pessoa, escrever no núcleo protegido) deixa de ser visto. O mesmo comando fora do `make` continua negado.
- `SHELL=...` e `--eval` na linha deixam de ser vistos, e um subagente revisor pode rodar `make` sem o hook ver a receita.
- O que vem logo depois de `$(...)` ou crases (o resto da palavra ou a palavra seguinte, mesmo uma opção) conta como alvo, então `make test > $(pwd)/deploy.log` e `make -j$(nproc) -C deploy test` pedem sem precisar, e em projeto `confidential` ou `restricted` pode ser negado. O erro é sempre pedir a mais.
- `make release` que só compila passa a pedir.
- Em projeto `confidential` ou `restricted`, os alvos de publicação são negados, como `npm publish`.

## Reversão

Reverter o commit do PR, `uv tool install --force .` e `aifw claude enable`. Nenhum dado é migrado.
