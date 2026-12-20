# Revisão independente — audit-cuts-decisions (rodada 1)

`aifw-security` e `aifw-adversary` revisaram em paralelo (ADR-0073) o diff `3bfd952..44aa11c`, os deltas e os critérios. Devolveram a seção na resposta e o orquestrador transcreveu. O Neon estava indisponível (`agy` devolveu `no output produced`), e os dois rodaram no modelo de reserva.

## Security

Modelo: Claude (fallback); conversation_id: n/a.

Escopo: `shell.py`, `hooks.py`, `routing.py`, `assessment.py`, `cli.py`, `context.py`, `impasse.py`, `intake.py`, `brownfield.py`, `gates.py`, `workspace.py`, schemas, scaffolds e `.aifw/permissions.yaml`, contra o modelo de ameaça aceito (ADR-0034, ADR-0037). O corte da prova por commit assinado é decisão aprovada e não entrou como achado.

### Achados

Nenhum achado provado.

### Conferido com cenário rodado

Projeto temporário criado por `init`; `test_cuts_*`, `test_hooks.py` e `test_hardening.py` com 222 passando.

1. Proteções fora do plano: nenhuma foi aberta.
   - `git commit -S`, `git -c commit.gpgsign=true commit`, `git commit --gpg-sign=ABC`, `git rebase -S` e `git merge -S` continuam `commit`; `git tag -s` continua `git-local`; `git -c commit.gpgsign=true push` continua `git-remote` e pede confirmação.
   - `git commit -S -am x && rm -rf build` continua pedindo confirmação.
   - Com impasse OPEN, `git commit -S` pede confirmação, e `Edit` e `rm -rf` são negados.
   - Núcleo fixo, aprovações humanas no shell do agente, leitura de `.env`, push e instalação: sem mudança.
   - `CONTROL` só alimenta a nota do relatório de sessão; o bloqueio usa `HARD_CONTROL` e `protectedPaths`, que não mudaram.
2. `context.py`: `depends-on` e `sources` continuam passando por `safe_path`, e os links por `inside`. Nenhuma dependência é lida. A saída não traz corpo de documento.
3. Envio para fora: o único envio com conteúdo do projeto é `decide()`, que aplica `redact`. Os ramos de Charter, specs e tentativas de impasse saíram. `mode` fora de `on` e `shadow` desliga o envio; projeto `confidential` ou `restricted` continua recusado.
4. `default_base`: só passa argumentos fixos ao git; o que segue para o `git diff` é o hash devolvido pelo `merge-base`. A chamada fica dentro do `try` do hook. Num branch com commit em `auth/login.py` e árvore limpa, o piso antigo dava L0 e o novo dá L2.
5. Revisão `hard` e limite do impasse: só endureceram.

### Ressalvas (sem prova de exploração; não reprovam)

- Piso que pode cair: se um commit do branch mexe em `auth/x.py` e a árvore desfaz essa mudança, o diff contra o merge-base não marca nada, enquanto o diff contra `HEAD` marcava. Raciocinado pelo código, não rodado.
- `default_base` faz até quatro chamadas git por pedido sem `timeout`. É o mesmo padrão do `git diff` que já rodava ali.
- `git tag -s` e `git -c core.sshCommand=... commit -S` deixaram de pedir confirmação. Vem do corte aprovado.

Não verificado: a `main` lado a lado (comparada pelo diff), a suíte inteira e o teste de symlink no Windows.

## Adversário

Modelo: Claude (fallback); conversation_id: n/a.

Escopo: o mesmo diff, os quatro deltas, a proposal (A1 a A9 e Non-goals) e o design. Cenários em pastas temporárias com o `.venv` do worktree.

### Achados

1. **O piso do diff fica menor do que na `main` quando a árvore desfaz um commit da branch.** Severidade: baixa.
   - Onde: `python/aifw/routing.py` (`default_base`) e a chamada no hook de pedidos. O hook passa só o merge-base, e `changed_files` faz `git diff --name-only <base>`: um arquivo que difere de `HEAD` mas é igual à base some da lista.
   - O que contraria: o design ("o piso só sobe") e o ADR-0076.
   - Cenário: repositório com `main`; branch `work` com um commit que altera `CONSTITUTION.md`; depois a alteração é desfeita na árvore, sem commit.
   - Evidência: `diff_floor(root, default_base(root))` dá L0; `diff_floor(root, None)`, o comportamento da `main`, dá L3.
   - Correção mínima: no hook, a união dos arquivos do diff contra a base e contra `HEAD`.

### Ressalvas

1. ADR-0076, CHANGELOG e `docs/routing.md` dizem que o piso fica no nível mais alto que a branch tocou até o merge. Se um commit desfaz outro, o piso volta a L0. Não piora em relação à `main`, mas a doc descreve algo que o código não faz.
2. Sem `origin/HEAD` e com um `main` local antigo, o piso sobe a mais, que é a direção permitida.
3. Em projeto novo, `aifw validate --level L2` sem `--change` também bloqueia em `independent-review` enquanto houver mudança L2 ou L3 ativa. Risks e CHANGELOG só citam `validate --change` e `spec archive`.
4. `docs/migrations.md` ainda cita `aifw resolve build` e `context index --write` nas notas antigas; a nota nova avisa.
5. `enabled(root, "intake")` devolve verdadeiro com o nome antigo na lista; nenhum código chama com outro recurso.
6. `policies/core.yaml` e a Constituição continuam citando effective policy; está nos Non-goals.

### Conferido sem achado

A1, A2 (inclusive projeto antigo com os dois arquivos e `spec.profiles: [web-ts]`), A3 (inclusive `mode: on` sem aspas, `true` e valor inválido, e logs antigos), A4, A5, A6 e A7 (HEAD destacado, worktree, nome com acento, `origin/HEAD` quebrado, histórias sem relação, sem branch padrão e sem git).

Não verificado: o build do wheel, a suíte completa, o Linux e o hook de pedidos de ponta a ponta no cenário do achado.

Resultado: reprovado
