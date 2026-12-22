# Design — Escrita externa proibida vale para PR e comentário

## Context

`item_findings` (`python/aifw/hooks.py`) libera itens com `discussion` sob `remoteMutation: branches` antes de chegar a `decide_action`, onde `denied` é conferido.

## Approach

- A exceção de discussão ganha uma condição: não vale quando `externalServices.writes` é `denied`. A escrita segue então para `decide_action`, que já devolve `policy-denies-external-write`. A leitura cai no ramo `external-read`, que já passa.
- Teste parametrizado em `tests_python/test_structure_leftovers.py`, visto falhar antes da correção.
- Docs: ADR-0080, `docs/claude-code.md`, nota no ADR-0077 e CHANGELOG.

## Decisions

- Corrigir na exceção, e não no classificador: `gh`, `gh api` e `curl` passam todos por ela.
- Só `denied` muda. Com `human-approval`, PR sem pergunta é a decisão do ADR-0037.

## Risks and rollback

- Projeto com `denied` e `branches` deixa de conseguir abrir PR pelo agente; quem quer isso usa `human-approval` ou `allowlist`. Este repositório usa `allowlist` e não muda.
- Conflito possível com a PRAC-30, que também edita `hooks.py`.
- Reversão: reverter o commit. Nenhum dado é migrado.
