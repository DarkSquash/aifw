# Revisão independente — Ajustes pequenos da auditoria

Seções devolvidas pelos revisores na resposta e gravadas aqui pela sessão, resumidas sem mudar a conclusão. Diff revisado: commit inicial da branch `claude/audit-small-items` contra `origin/main`.

## Security

Modelo: gemini-4-neon-high; conversation_id: 21bdaa17-44ff-43d2-9102-0498c587e79c

Achados de segurança provados: nenhum. O diff não altera `hooks.py`, `hook_control.py`, `hook_roles.py`, `shell.py`, `indirect.py` nem `permissions.yaml`, e não traz dependência ou segredo novo. Nenhuma frase de não aprovação passa a aprovar; `project_path(..., file=True)` recusa `..`, pasta, arquivo ausente e destino fora do projeto.

Ressalvas, lidas no código e não reproduzidas (o hook negou o script do revisor):

1. `common.py`: no Windows, com a trava presa por mais de cerca de 1 s, a leitura com `number` deve falhar com `PermissionError`; a docstring e o ADR-0095 diziam que grava mesmo assim.
2. `specs.py`, anterior à mudança: backtracking exponencial com "pode sim " repetido e "não" no fim; exige que a própria pessoa mande o texto.
3. `common.py`, anterior: `"id": null` ou texto no log causa `TypeError`.
4. `common.py`, anterior: linha truncada sem quebra no fim do log faz o registro seguinte se perder.
5. `cli.py`, anterior: a evidência é gravada como foi digitada, inclusive caminho absoluto.
6. `hook_session.py`: `runs show --session ""` vale como sessão omitida.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 009cfb01-d5d1-4511-b8c6-8547a10f22cb

Nenhum achado reprova a mudança. Conferido por sonda só de leitura: exemplos do critério 1, adoção do aifw `current` com `added` e `removed` (critério 4) e `runs show` com sessão inexistente.

Ressalvas: `runs show --session ""` não falha (reproduzido); texto do ADR-0095 impreciso no Windows sem a trava; evidência gravada como digitada; dois polegares seguidos sem espaço não aprovam (reproduzido); `id` não inteiro no log gera `TypeError`, como antes.

## Tratamento das ressalvas

Corrigidas depois da revisão: `runs show --session ""`, o texto da trava e o limite dos emojis colados. As demais são anteriores à mudança ou raras e ficam como estão.
