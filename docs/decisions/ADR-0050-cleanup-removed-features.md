# ADR-0050: Alinhar Constituição, Charter e specs com os recursos removidos

- Status: accepted
- Date: 2026-11-29
- Impact: L3
- Change: `cleanup-removed-features`
- Amends: CONSTITUTION.md §9 e §13 (remoção do break-glass e do waiver), ADR-0047 (item 5, que deixou a Constituição para uma revisão L3)
- Relates: ADR-0047 (remoção de waiver, break-glass, eval e gates check), ADR-0048 (classificação em dois eixos e cinco papéis)

## Contexto

O ADR-0047 removeu `aifw waiver`, `aifw break-glass`, `aifw eval` e `aifw gates check`, e o ADR-0048 substituiu a cascata do ADR-0042 (planner, lead, worker, senior) por cinco papéis. O código, o hook e os templates já refletem as duas decisões. Os textos normativos e as specs aceitas não:

- `CONSTITUTION.md` §9 diz que "Break-glass exige incidente, escopo exato, aprovação humana, expiração, evidência e revisão posterior", e o §13 ("Waivers e exceções") exige rule ID, escopo, aprovador e expiração para exceções que o framework não aceita mais. O ADR-0047 (item 5) deixou isso pendente porque editar a Constituição é mudança L3 (§15).
- `README.md` princípio 6 ("Exceções expiram, têm escopo, checkpoint e aprovação") descreve um mecanismo que não existe.
- `.aifw/charter.yaml` lista "conformance evals" no escopo; o recurso saiu e o que resta é a avaliação de roteamento (`aifw route eval`).
- `claude-subagents` ainda exige os papéis aposentados e o aviso de aninhamento (`REQ-SUBAGENTS-NESTING`); `REQ-ASSESSOR-COMPLEXITY-PATH` ainda cita os caminhos FAST/WORK/PLANNED/CRITICAL e o `aifw-senior`.

Uma Constituição que prevê exceções com expiração convida o agente a pedir uma exceção que o hook não concede, e specs aceitas que descrevem papéis inexistentes fazem `aifw spec analyze` e os revisores medirem o código contra um contrato velho.

## RFC

### Motivação

Manter normas, Charter e specs iguais ao comportamento real. Divergência entre o texto normativo e o hook é risco de segurança: quem lê a Constituição espera um caminho de exceção que não há, e quem implementa pode reintroduzi-lo achando que é requisito.

### Decisão

1. `CONSTITUTION.md` §9: sai a frase sobre break-glass; entra "Ação que a política manda confirmar exige confirmação humana a cada vez; não há exceção temporária."
2. `CONSTITUTION.md` §13: o título passa a "Exceções", e o texto a "Não há waiver nem exceção temporária (ADR-0047). Gate que não passa se corrige, ou muda-se `.aifw/gates.yaml` com confirmação humana, ou registra-se uma ADR. Invariantes irrenunciáveis não se alteram assim." A linha "Preferência estética é substituível; segurança, aprovação, evidência e persistência arquitetural não são." fica. A Constituição passa a refletir a remoção do break-glass e do waiver decidida no ADR-0047.
3. `README.md` princípio 6: "Não há exceção temporária: gate que não passa se corrige, ou muda por confirmação humana ou ADR."
4. `.aifw/charter.yaml`: "conformance evals" vira "avaliação de roteamento". Isso reabre o Charter; a pessoa o reaprova com `aifw intake approve`.
5. Specs aceitas, por deltas da mudança e `aifw spec sync`:
   - `claude-subagents`: `REQ-SUBAGENTS-CASCADE`, `-DELEGATION` e `-INSTALL` passam à cascata e aos cinco papéis do ADR-0048; `REQ-SUBAGENTS-NESTING` sai, porque nenhum subagente lança outro e o aviso saiu do código.
   - Os papéis aposentados deixam de ser descritos como parte da cascata; os nomes só aparecem como negação ou como lista dos aposentados.
   - `task-assessor`: `REQ-ASSESSOR-COMPLEXITY-PATH` passa ao caminho `L2-SAFE` no registro e no JSON ("L2 SAFE" no contexto) e ao `aifw-executor` chamado com `model: opus` em L3 CRITICAL.
6. Nenhum código, schema ou formato persistido muda. Não se cria substituto para a exceção temporária: a saída de um gate que não passa é corrigir, mudar `.aifw/gates.yaml` com confirmação humana, ou registrar uma ADR.

### Alternativas

- Deixar a Constituição como está e tratar a divergência como pendência: mantém uma norma falsa e o convite a reintroduzir exceções; o ADR-0047 já tinha aceitado a pendência só até esta revisão.
- Manter o §13 com a nota "recurso removido": preserva um mecanismo morto no texto normativo e obriga a ler a nota para entender a regra.
- Manter o waiver na Constituição como possibilidade futura: contraria a decisão de produto do ADR-0047 (sem uso real, só superfície); se a necessidade surgir, um novo ADR a reintroduz com desenho próprio.
- Editar as specs aceitas à mão: viola o ciclo de deltas e o archive validado; o `spec sync` existe para isso.
- Trocar "conformance evals" por nada no Charter: o escopo continua descrevendo a avaliação de roteamento, que existe; só o nome antigo é falso.

### Riscos

- Reabrir o Charter bloqueia o que dele depende até a reaprovação. Aceito; a pessoa roda `aifw intake approve` logo depois.
- Sem exceção temporária, um gate com falso positivo exige mudar `.aifw/gates.yaml` (com confirmação) ou uma ADR; mais atrito, mas auditável. É o que o ADR-0047 já decidiu.
- Texto de requisito que afirme mais do que o código faz seria falso; mitigado conferindo cada frase contra `assessment.py`, `claude.py`, `templates/claude/agents/` e `tests_python/test_cascade.py`, e pela revisão independente.
- Ficam outros requisitos de `claude-subagents` com resquício da cascata antiga (`REQ-SUBAGENTS-REVIEW-PROFILE`, `REQ-SUBAGENTS-REVIEW-FLOW`); são tratados à parte se a pessoa decidir.

## Consequências

- A Constituição, o README e o Charter dizem o que o hook faz; um agente não tem mais base textual para pedir waiver ou break-glass.
- As specs aceitas descrevem cinco papéis e a cascata do ADR-0048; `aifw spec analyze` e os revisores passam a medir o código contra o contrato certo.
- O Charter fica pendente até `aifw intake approve`.
- Mudanças futuras que queiram uma exceção temporária precisam de ADR própria e de nova revisão da Constituição (§15).

## Rollback

Reverter o commit da mudança: Constituição, README, Charter e specs aceitas voltam ao texto anterior, e o Charter precisa ser reaprovado. Nenhum dado ou formato muda, então não há migração de volta.
