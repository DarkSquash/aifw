# Revisão independente, rodada 1 — audit-hook-reliability

Diff revisado: `c2eebf0..105f0ac`, sem a pasta da mudança. Os dois revisores rodaram em paralelo e devolveram a seção na resposta; a sessão orquestradora as transcreveu aqui. O Neon ficou indisponível para os dois (`agy` devolveu "no output produced" duas vezes), então ambos revisaram no fallback com `model: opus`.

## Security

Modelo: Claude (fallback); conversation_id: n/a (o Neon não respondeu)

Escopo: o diff em `python/aifw/` (hooks, shell, specs, context, assessment, common, gates, cli, claude, secrets, indirect, routing, signing), `threat-model.md`, critérios A1 a A15, `agent-autonomy.delta.yaml` e `tests_python/test_chat_approval.py`. Docs, templates e o resto dos testes só por cima. Sem busca de bypass por grafia ou nome (ADR-0034, ADR-0037).

### Achado 1 (média): o chat grava como aprovação uma resposta que impõe condição

- Onde: `python/aifw/specs.py:445`, alternativa `|^sim,?\s+aprovar\b` de `APPROVING`; efeito em `approving()` e `record_chat_approval()`.
- Categoria: autorização / aprovação humana (T-001, REQ-AUTONOMY-APPROVAL-WHOLE-REPLY).
- Cenário: com um plano esperando resposta, a pessoa digita "Sim, aprovar, mas espera eu revisar o ADR antes". O hook grava `approval.md`, grava `approval` em `change.yaml` e apaga o pedido. A alternativa só confere o começo, e o diff tirou a lista `HOLDING` que barrava esses casos.
- Prova: na HEAD, `approving()` devolve `True` para "Sim, aprovar, mas espera eu revisar o ADR", "sim, aprovar só depois que os testes passarem" e "Sim, aprovar não, cancela". A função da main (`c2eebf0`) devolve `False` nos dois primeiros: regressão. De ponta a ponta, num projeto temporário, a primeira frase gerou "AIFW: aprovação da mudança big registrada" e criou `.aifw/changes/active/big/approval.md`.

### Ressalvas (sem prova de exploração)

1. Falha de handler no PreToolUse vira `ask` em vez de derrubar o hook (intencional, D3, A2). Não verificado: o `ask` em `--permission-mode bypassPermissions` e em `-p`. Payload JSON que não é objeto sai com 0 e sem saída.
2. `redact` não apaga `{"password": "hunter2xyz"}` (a aspa antes do `:` impede o casamento); `secrets.PATTERNS` também não detecta, então A10 se cumpre. Risco residual T-004, anterior ao diff.
3. `review_verdict`: `> Resultado: reprovado` em citação não conta; cerca ``` aberta e não fechada esconde um `reprovado` posterior. Exigem formato fora do template.
4. `awaiting_reply` + `approved()`: um `request-approval` novo numa mudança já aprovada não congela a sessão e o pedido fica lá.
5. `delegation_gap`: `model` desconhecido conta como topo (D4, aceito).
6. Stop durante a espera do plano adia a cobrança, não a cancela.
7. Conferido sem problema: `Monitor` só no PreToolUse; núcleo fixo por caminho continua negando `.aifw/changes/**/approval.md` e `change.yaml`; `command` continua em `WRAPPERS`; veredito só sobe; `HookError` e o motivo do `ask` passam pelo `redact`.

## Adversário

Modelo: Claude (fallback); conversation_id: n/a

Escopo: o mesmo diff, os deltas de spec, A1 a A15 e o `threat-model.md`. Reproduções em pastas temporárias fora do projeto. Suíte inteira não rodada (fica com o `aifw-qa`).

### Achado 1 (alta): "Sim, aprovar" seguido de condição grava aprovação humana

O mesmo defeito do achado 1 de Security. Reprodução pelo fluxo `say()` dos testes: `sim, aprovar mas espera` gravou `approvedBy: human:DarkSquash`; o controle `sim, mas espera` devolveu `approval: None`. `sim, aprovar mas espera`, `sim, aprovar só depois que eu revisar o threat model` e `sim aprovar, mas não agora`: main `False`, HEAD `True`.

### Achado 2 (baixa): no shell, `change.yaml` e `approval.md` fora de `.aifw/changes/` continuam negados

- Onde: `python/aifw/hooks.py`, `control_target`, ramo do shell: `controls = (*HARD_CONTROL, *protected)` ainda inclui os nomes soltos, e o filtro `core` só foi aplicado no ramo de edição.
- Contra: o statement de REQ-HOOK-CONTROL-NAMES ("change.yaml e approval.md só contam sob .aifw/changes/").
- Cenário: `echo x > docs/approval.md`, `cp a.md docs/approval.md` e `sed -i s/a/b/ src/billing/change.yaml` são negados como núcleo fixo; `Edit` nos mesmos caminhos passa. Não é regressão (a main já negava) e SCN-HOOK-CONTROL-NAMES e A11 passam.

### Ressalvas

- R1. `cat .aifw/runs/x.jsonl | jq .`, `cat .claude/settings.json | jq .` e `ls .aifw/runs | xargs echo` são negados: programa desconhecido conta como escrita em `shell.py`, anterior ao diff.
- R2. A9: o `timeout=4` limita cada espera de socket, não DNS nem resposta aos poucos. Não reproduzido.
- R3. Comentário em `python/aifw/claude.py` ainda diz "60 s covers the three retries"; agora há uma repetição.
- R4. `review_verdict` não trata cercas `~~~` nem de quatro crases.

Não verificado: A1 e A3 em processo real com cp1252, a suíte em Linux e `model: inherit` na ferramenta Agent.

Resultado: reprovado
