# Design — Cortes e decisões (auditoria geral, etapa 3)

## Context

Estado na `main` (`3bfd952`), conferido no código:

- `signing.py` (34 linhas) é chamado em três pontos: `intake.assess_intake`, `brownfield.assess_adoption` e `hooks.evaluate` (decisão de impasse sem assinatura volta a `HUMAN_REVIEW`). O `shell.py` classifica `git commit -S` e afins como `signing`, e o hook pede confirmação. Este repositório tem `approvals.requireSignedCommit: true`; o merge por squash tira a prova do Charter e da adoção.
- `policy.py` (158 linhas) só é usado por `aifw resolve build/check`. Nenhum código lê `.aifw/effective-policy.json` nem `.aifw/framework.lock.yaml`; o `workspace.py` só grava o segundo no `init`. `policies/core.yaml` só é lido pelo resolvedor.
- `assessment.py` tem quatro recursos (`FEATURES` em `common.py`). `compare_attempt` (impasse) só registra. `review_intake` e `review_traces` devolvem `weakAnswers` e `weakTraces`, que a skill usa como aviso. O relatório traz `criteria` e `criteriaMet`, sem caminho de ativação desde o ADR-0037. `mode: shadow` é o modo ligado.
- `context.py` grava `.aifw/context-index.json` com `context index --write` e o `check_context` compara os hashes (`DOCUMENT_CHANGED`). Este repositório não tem snapshot. `scope`, `intents` e `required` são validados e não têm leitor desde o ADR-0065.
- O scaffold e o `profiles/python/gates.yaml` criam `independent-review` como `audit`.
- O hook de pedidos chama `assess(..., use_diff=True)` sem base, e `routing.changed_files` compara com `HEAD`.
- `impasse.record_attempt` conta só `failure` no limite.

## Approach

1. Assinatura: apagar `signing.py`; tirar as três chamadas e os motivos de assinatura que elas devolvem; tirar a classe `signing` do `shell.py` e o pedido de confirmação do hook; manter `requireSignedCommit` no `permissions.schema.json`, com a descrição de que é ignorada; tirar a chave do `.aifw/permissions.yaml` deste repositório. A próxima ação do intake passa a depender só do registro de aprovação do Charter (adopt-12).
2. Resolvedor: apagar `policy.py`, os dois comandos, os dois schemas, os dois arquivos gerados deste repositório e as entradas do scaffold; tirar os dois nomes da lista `CONTROL` do `hooks.py`; trocar o teste do resolvedor por um teste de que `policies/core.yaml` valida contra o seu schema, se o schema continuar existindo.
3. Avaliador: `FEATURES` fica só com `tasks`; saem `compare_attempt`, `review_intake`, `review_traces`, as perguntas e formatos deles, `pending_notices` (o início de sessão não anuncia mais relatório), `ACTIVATION`, `criteria` e `criteriaMet`; os três pontos da CLI deixam de chamar o avaliador; `settings` aceita `on` e `shadow`, e o `aifw.yaml` deste repositório usa `mode: "on"` com aspas (leitor YAML 1.1 lê `on` sem aspas como verdadeiro); o schema do manifesto aceita `on` e continua aceitando os nomes antigos de recurso, que são ignorados, como já se faz com `decisions`. `criticalDemoted` fica.
4. Contexto: tirar a opção `--write`, a gravação do snapshot, a comparação, `fingerprint` e `check_context` (os dois comandos e o gate usam `build_index`); `build_index` deixa de validar e de devolver `scope`, `intents`, `required` e a estimativa de tokens; apagar `schemas/context-index.schema.json` se nada mais o usar; o gate `context-integrity` deixa de citar o snapshot como evidência.
5. Peso morto: apagar `evals/`, `schemas/change-case.schema.json` e `templates/change-case.yaml` e as referências; o nome de artefato `change-case` em `routing.py` fica. Tirar a sondagem de WSL do `doctor` e as chaves `wsl` e `guidance`.
6. Gate de revisão: `enforcement: hard` para `independent-review` no scaffold e no profile python. `session-conformance` não muda no código; a doc passa a dizer o que o código faz.
7. Piso do diff: uma função que devolve o merge-base com o branch padrão (`origin/HEAD`, depois `main`, depois `master`) ou nada; o hook de pedidos soma o diff contra essa base ao diff contra `HEAD`. O `--base` manual continua igual.
8. Impasse: contar `outcome != "success"` no limite.
9. Documentação: ADR-0076, CHANGELOG com a seção de atenção ao atualizar, docs e skill sem os comandos e avisos cortados, catálogo e mapa regenerados, referência da CLI regenerada.

## Decisions

- A chave `requireSignedCommit` e os nomes antigos de recurso ficam aceitos e ignorados: um projeto que os tem não pode passar a falhar no hook por causa de um corte.
- `policies/core.yaml` e a Constituição não mudam. Emendar a Constituição é outra mudança, com rito próprio.
- Os avisos `weakAnswers` e `weakTraces` saem junto com os recursos. Na etapa 2 os dois traços fracos apontados eram falsos, e os recursos mandam texto do Charter e das specs para um serviço externo.
- `context index` continua existindo como inventário de leitura; só a gravação sai.
- `--dry-run`, `spec show` e `--json` ficam: tirar quebraria comandos que a skill e as pessoas usam, sem ganho.
- Os campos da descoberta ficam: cortá-los mudaria o retrato da adoção de todo projeto adotado.
- ADR novo: ADR-0076.

## Risks and rollback

- Projeto que dependia da prova por commit assinado perde essa barreira. É endurecimento contra agente malicioso, fora do escopo desde o ADR-0034 e o ADR-0037; o CHANGELOG avisa.
- Script que chama `aifw resolve check`, `aifw context index --write` ou `aifw assess report --feature intake` passa a falhar. O CHANGELOG lista os três.
- Projeto novo passa a ser bloqueado por revisão reprovada ou sem a linha `Resultado:`. Projetos existentes não mudam, porque o gate deles já está gravado.
- Com a base no merge-base somada a `HEAD`, uma tarefa longa mantém o piso alto depois de commits, e o piso nunca fica abaixo do piso contra `HEAD`; um commit que desfaz outro tira o arquivo da conta.
- Caso de impasse com tentativas inconclusivas pode abrir antes do que abria.
- Depois do merge, a pessoa reaprova o Charter (`aifw intake approve`) e refaz a adoção deste repositório, se o `intake status` ainda pedir.
- Rollback: reverter o commit de squash do PR. Nenhum dado de projeto é migrado; os arquivos apagados são gerados ou sem leitor, e os logs em `.aifw/assessments/` não são tocados.
