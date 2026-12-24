# Proposal — Verificação confiável

## Intent

O aviso de código não verificado (Stop) e o resumo de sessão precisam contar só teste que terminou bem. Hoje contam teste que ainda nem terminou, deixam passar comando que não roda teste, não reconhecem executores comuns e cobram testes por código que veio da `main`. Reproduções na auditoria PRAC-50 (itens 1, 3, 4 e 11).

## Scope

- Comando lançado em segundo plano não conta como verificação.
- `aifw validate` que termina sem bloqueio grava a própria verificação no log da sessão, em primeiro ou em segundo plano.
- Opções que não rodam teste e o nível L0 não contam.
- Mais executores de teste reconhecidos.
- Código commitado que já está igual na branch padrão remota não é cobrado.
- A leitura do log espera a trava de outro processo.
- Testes para duas regras sem cobertura: revisor pode rodar código opaco; `validate` bloqueia com artefato obrigatório ausente.

## Non-goals

- Mudar decisões do hook (allow, ask, deny) sobre qualquer comando.
- Saber o resultado de um `pytest` avulso em segundo plano: quem precisa disso usa `aifw validate` ou roda em primeiro plano.
- Itens 2, 5 a 10, 12 e 13 da auditoria.

## Acceptance

1. Um teste lançado com `run_in_background`, ou que o Claude Code moveu para segundo plano, não libera o Stop.
2. `aifw validate --change` ou `--level L1` ou maior, terminado sem bloqueio dentro de uma sessão, libera o Stop para o código que existia quando começou; código editado durante a execução continua pendente; com bloqueio, nada é gravado.
3. `pytest --version`, `--help`, `--collect-only` e `aifw validate --level L0` não liberam o Stop.
4. `python -m unittest`, `vitest`, `jest`, `tox`, `nox`, `bun test`, `make test`, `npm run test:unit` e a forma com `npx` liberam o Stop quando passam.
5. Um `git pull` que só traz código da branch padrão não cobra testes; edição ou commit próprio continua cobrando, mesmo depois de enviado à branch de trabalho.
6. Com o log travado por até 1 s, o Stop decide igual a sem trava.
7. Retirar cada uma das duas regras do último item do escopo faz a suíte falhar.
8. A comparação de um lote de comandos entre a `main` e a branch não mostra nenhuma decisão diferente.
