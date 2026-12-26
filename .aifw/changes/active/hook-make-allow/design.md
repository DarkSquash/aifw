# Design — Hook: make roda sem pedir, exceto alvos de publicação e deploy

## Context

`indirect.make_requests` lê o Makefile, expande variáveis, segue pré-requisitos e julga as receitas com as regras dos comandos diretos (ADR-0034). A opção escolhida pelo usuário troca essa leitura por uma regra sobre o nome do alvo. Vem depois dos ADR-0090 e ADR-0093, já na `main`.

## Approach

1. **`shell.py`**: `MAKES` passa a morar aqui. Uma função pequena separa os alvos da linha (pula opções, redirecionamentos com o destino, o valor de `-C`, `-f`, `-I`, `-o`, `-W` e `-E`, também no fim de um grupo de opções sem valor, e das formas longas, inteiras ou abreviadas, e `VAR=valor`) e procura no nome, sem diferenciar maiúsculas:
   - `deploy` em qualquer parte, ou `destroy` como palavra: pedido `deploy` de produção;
   - `publish` em qualquer parte, ou `release`, `push` e `upload` como palavra: pedido `publish`.

   O julgamento fica em `segment_requests`, fora da cadeia de `elif`. Os dois tipos se somam (`make deploy publish` dá os dois), são julgados mesmo com variável antes (`ENV=prod make deploy`), já pedem confirmação e seguem a política do projeto. Os outros alvos caem no caso de programa desconhecido, que roda sem pedir.
2. **`indirect.py`**: saem `make_options`, `substitute`, `expand`, `make_rules`, `built_by_function`, `make_commands`, `make_requests`, `CYCLE`, `CONDITIONALS`, as constantes `MAKE_*` e `MAKES`, o ramo de `make` em `files_run` e a chamada em `requests`. O texto do módulo é ajustado.
3. **`shell.py`**: saem `assess verdict` e `record_verdicts`.
4. **Testes**: saem os casos de Makefile de `test_indirect_code.py`; os que misturam `make` com outros comandos perdem só o caso de `make`. Entra um teste parametrizado com os critérios 1 a 3. Em `test_false_blocks.py` sai `aifw assess verdict 7 --agree`.
5. **Documentação**: ADR-0094, status do ADR-0034, `docs/claude-code.md`, `docs/security.md` se citar, `README.md`, `CHANGELOG.md` e gerados.

## Decisions

- Nome do alvo, não conteúdo. `release`, `push` e `upload` entram em "parecidos" porque são nomes comuns de alvo que publica; `destroy`, porque derruba infraestrutura.
- `make` sem alvo roda sem pedir, mesmo que o alvo padrão publique: descobrir o alvo padrão exigiria ler o arquivo.
- Variável de ambiente que muda o programa (`MAKEFLAGS=... make`) continua como código opaco, pela regra geral, e os alvos também são julgados.
- Impacto L2, como nos ADR-0090 e ADR-0093: o hook protege contra erros do agente e não é a fronteira de segurança, que é o sandbox do sistema (ADR-0034).

## Risks and rollback

- **Aceito pelo usuário:** uma receita com outro nome que faça push na `main` ou publique passa sem pedir.
- **Consequência da mesma escolha:** o que o hook hoje nega dentro de uma receita (mostrar segredo, aprovar no lugar da pessoa, escrever no núcleo protegido) também deixa de ser visto. O mesmo comando fora do `make` continua negado.
- **Também deixam de ser vistos:** `SHELL=...` e `--eval` na linha; um subagente revisor pode rodar `make` sem o hook ver a receita.
- **Pedido a mais:** `make release` que só compila passa a pedir, e o que vem logo depois de `$(...)` ou crases, mesmo uma opção, conta como alvo (`> $(pwd)/deploy.log` e `-j$(nproc) -C deploy test` pedem).
- **Política confidencial:** em projeto `confidential` ou `restricted`, os alvos de publicação são negados, como já acontece com `npm publish`.
- Rollback: reverter o commit do PR. Sem migração de dados.
