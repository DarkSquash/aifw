# Proposal — Ajustes pequenos da auditoria

Itens 9, 10, 12 e 13 da auditoria PRAC-50 (issue PRAC-61).

## Problema

- "Aprovo o plano", "pode prosseguir" e "sim 👍" não aprovam e derrubam o pedido.
- Uma mudança L2 fecha sem o "sim" registrado e o `validate` não avisa.
- A adoção aprovada vence a cada ADR ou documento novo, e o `discovery.json` do aifw foi editado à mão (PR 31), então toda sessão abre com "Intake is incomplete".
- `impasse attempt` aceita evidência que não existe, `runs show` de sessão inexistente sai como aprovado e duas avaliações gravadas ao mesmo tempo recebem o mesmo número.

## Critérios de aceitação

1. Aprovam: "aprovo o plano", "aprovado o plano", "aprovo a mudança", "pode prosseguir", "pode continuar" e "sim 👍". Não aprovam: "👍" sozinho, "aprovo o plano, mas espera", "aprovo o plano A e muda o B", "pode prosseguir com a revisão antes?".
2. `aifw validate --change` de uma mudança L2 sem aprovação sai com aviso, sem bloquear; com aprovação, sem aviso; L3 continua bloqueando. `--set ready` e `archive` de L2 seguem como antes.
3. Adoção aprovada continua `current` quando arquivos entram ou saem, e o `adopt status` lista a diferença. Catálogo aprovado que mudou continua `invalid`; adoção ainda não aprovada continua `stale`.
4. No aifw, a parte da adoção em `aifw intake status` fica `current`, sem nova análise e sem entrada nova no `PROJECT_MAP.md`.
5. `impasse attempt` e `impasse revalidate` recusam evidência que não é arquivo do projeto, sem gravar nada. `runs show --session <inexistente>` sai com erro; `latest` sem registros continua como hoje.
6. Doze gravações simultâneas no log do avaliador recebem doze números diferentes.

## Fora do escopo

- Bloquear L2 sem aprovação (ADR-0037).
- As duas suspeitas do relatório.
- O Charter e o `docs/project-blueprint.md` do aifw: segunda entrega, em PR próprio, porque depende de um comando da pessoa no terminal.
