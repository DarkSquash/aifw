# ADR-0105: Saem as opções `opaqueCode` e `changeScope`

- Status: accepted
- Date: 2026-12-28
- Impact: L2
- Change: `trim-hook-tests`, PRAC-67
- Altera: [ADR-0019](ADR-0019-hook-hardening.md) (`eval`, código codificado e pipe para shell não pedem), [ADR-0025](ADR-0025-approval-scope.md) (código ilegível não pede), [ADR-0030](ADR-0030-more-autonomy.md) (sai `opaqueCode` e a sugestão de gravar em arquivo), [ADR-0034](ADR-0034-hook-indirect-code.md) (código ilegível não pede; saem o aviso de script alterado e as marcas de ilegível), [ADR-0037](ADR-0037-agent-autonomy.md) (sai `opaqueCode`), [ADR-0039](ADR-0039-approved-scope.md) (sai `changeScope`), [ADR-0041](ADR-0041-quiet-enable-and-status.md) (mudar os `paths` do plano não pede), [ADR-0056](ADR-0056-ask-only-delete-install.md) (saem as duas opções), [ADR-0077](ADR-0077-audit-structure-commands.md) (sai `changeScope`), [ADR-0090](ADR-0090-ask-only-what-matters.md) (rede em código não depende de `opaqueCode`) e [ADR-0094](ADR-0094-make-goals.md) (variável antes de `make` não é código opaco)

## Contexto

O `changeScope: ask` vinha desligado desde o ADR-0056. O aviso de script alterado só marcava o comando como ilegível, o que `opaqueCode: allow`, padrão dos projetos novos, deixava rodar. As marcas de ilegível ainda escondiam ações: `PAGER=x gh pr merge 1` e `git -c core.hooksPath=x push origin main` rodavam sem pedir com `opaqueCode: allow`.

## Decisão

A pessoa decidiu o fim do `opaqueCode` em 28/12/2026.

- Sai `changeScope`. A chave continua aceita no `permissions.yaml` e é ignorada. Editar fora dos `paths` do plano não pede. `orchestration.mode` não muda.
- Sai `opaqueCode`. Código que o hook não lê (`eval`, `python -c`, scripts) roda sem pedir. A chave continua aceita e é ignorada. Projeto com `ask`, ou sem a chave, passa a valer como `allow`.
- Sai o aviso de script alterado no mesmo comando.
- Saem as marcas de ilegível por variável de ambiente, por configuração do git que roda outro programa e por `script-shell`. O comando que vem com elas é julgado pelo que é.
- A marca de `env -S` fica, porque nega a linha que cita o núcleo fixo. O comando dentro dele continua sem ser visto, como na `main`.
- O que o hook lê dentro do código (push, publicação, segredo, chamada de aprovação) segue pela própria regra. Nome de rede em código segue negado com dados `confidential` ou `restricted` e com escrita externa `denied`.

Comparado com a `main`, o hook novo decidiu igual para a sessão principal em 8.465 comandos: 5.670 do histórico deste repositório, 872 que o hook tinha barrado ou perguntado e 1.923 dos testes. Para os revisores, 16 ficaram mais rígidos: `git config` e `git -c` com chave que roda programa deixam de contar como código ilegível. O histórico é só deste repositório.

## Riscos aceitos

- Não há como pedir confirmação para código que o hook não lê.
- Quem usa `changeScope: ask` deixa de receber a confirmação, sem erro.
- Um arquivo existente alterado e executado na mesma linha é julgado pelo conteúdo anterior.
- `eval 'git push origin main'` e `env -S 'git push origin main'` continuam sem ser vistos, como na `main`.
- Deixa de ser visto também um comando escrito num valor de configuração do git (`git -c core.fsmonitor='rm ...' status`), de uma variável (`GIT_EXTERNAL_DIFF=./x.sh git diff`, `BASH_ENV`) ou de `script-shell`. Antes, a marca de ilegível dessas formas negava a linha quando o valor citava um arquivo do núcleo fixo, e pedia durante um impasse aberto. Agora, se a linha em si só lê, ela roda. É forja deliberada ou configuração, fora do que o hook protege (ADR-0034, ADR-0096).
- `git config` de uma chave que roda programa conta como alteração local do git.
- `git -c <chave>=... push` numa branch de trabalho passa a pedir também para essas configurações, como já acontecia com outras chaves de `-c`.
- A forma `PAGER=x env -iS '' rm .claude/settings.json` passou a rodar sem objeção.

## Reversão

Reverter o PR. Não há dado a migrar.
