# Revisão independente — attempt-limit-five

## Security

Modelo: gemini-4-neon-high; conversation_id: 66f5b323-de6e-4c77-847d-28e28c6c5c4d

**Escopo (rodada 1):** o diff `attempt-limit-five`, a proposta, o modelo de ameaça, os três deltas e `python/aifw/impasse.py`.

**Achados provados:** nenhum.

Conferido no código:

- `python/aifw/impasse.py:64` é a única mudança de comportamento no código: o teto passa a 5 em qualquer nível.
- `python/aifw/impasse.py:57-58`: a estratégia repetida sem sucesso ainda abre `OPEN` na hora.
- `python/aifw/impasse.py:67` e `:139-142`, com `python/aifw/hooks.py:346-355`: desde a primeira falha o caso tem `stopDestructiveChanges=True` e o hook nega a mutação destrutiva.
- Os commits da branch não alteram o hook nem `.aifw/permissions.yaml`.

**Ressalvas (sem prova, não reprovam):**

1. Os limites de 5 reprovações de revisão e de 5 recusas do Merger são só instrução, sem bloqueio mecânico. Já era assim com o limite de 3.
2. Em L2/L3, as mudanças não destrutivas agora se acumulam por até 4 falhas distintas em `SUSPECTED` antes do congelamento (antes, 1). O `threat-model.md` aceita esse risco.

**Não verificado:** os testes não foram rodados nesta etapa. O Gemini não leu `.aifw/permissions.yaml`, `shell.py` nem `indirect.py`, que o diff não altera.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 229dd2aa-5c13-4aee-a3b5-561796c25b4d

**Escopo (rodada 1, eixo Spec):** o diff de `attempt-limit-five`, a proposta e os critérios, o modelo de ameaça, os três deltas e `python/aifw/impasse.py`.

**Achados:** nenhum achado provado, nem do Neon nem da conferência do invólucro.

**Conferências:**

- Sonda direta de `record_attempt` em L0, L1, L2 e L3: quatro tentativas sem sucesso (alternando `failure` e `inconclusive`) deixam o caso `SUSPECTED`, a quinta o deixa `OPEN` com `distinct-attempt-limit`, e a estratégia repetida abre na segunda com `repeated-strategy`.
- Testes direcionados dos arquivos alterados e de `test_impasse_success.py`: 23 passaram (297 fora do filtro `-k`).
- Os três deltas, comparados com `specs/current/`, mantêm os cenários existentes e só trocam o limite.
- Busca por texto antigo ("terceira", "duas", "L2/L3, 2") em docs, templates, políticas, schemas e código: só restam os trechos de `specs/current/` que os deltas atualizam no archive. O "falhar duas vezes" de `docs/claude-code.md:82` é o aviso do hook, que a proposta exclui.

**Ressalvas (não reprovam):**

- A suíte completa e os gates não foram rodados nesta etapa; ficam com o `aifw-qa`.
- A CLI instalada só passa a usar o limite novo depois de `uv tool install --force .`; o `CHANGELOG.md` já avisa.
