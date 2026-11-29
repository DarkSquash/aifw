# Proposal — Limpar referências a recursos removidos

## Intent

O ADR-0047 removeu waiver, break-glass, `aifw eval` e `aifw gates check`, e o ADR-0048 trocou a cascata do ADR-0042 por cinco papéis. Ficaram textos normativos e specs aceitas que ainda descrevem o que já não existe: a Constituição (§9 e §13), o princípio 6 do README, o escopo do Charter ("conformance evals") e as specs `claude-subagents` e `task-assessor`. Esta mudança alinha esses textos ao código, sem alterar código nem comportamento. Editar a Constituição é L3 (§15) e a decisão fica registrada no ADR-0050.

## Scope

- `CONSTITUTION.md`:
  - §9: sai a frase "Break-glass exige incidente, escopo exato, aprovação humana, expiração, evidência e revisão posterior."; entra "Ação que a política manda confirmar exige confirmação humana a cada vez; não há exceção temporária.".
  - §13: o título passa a "## 13. Exceções"; o texto passa a "Não há waiver nem exceção temporária (ADR-0047). Gate que não passa se corrige, ou muda-se `.aifw/gates.yaml` com confirmação humana, ou registra-se uma ADR. Invariantes irrenunciáveis não se alteram assim."; a linha "Preferência estética é substituível; segurança, aprovação, evidência e persistência arquitetural não são." fica.
- `README.md`, princípio 6: "Não há exceção temporária: gate que não passa se corrige, ou muda por confirmação humana ou ADR."
- `.aifw/charter.yaml`, linha 19: "conformance evals" vira "avaliação de roteamento". Isso reabre o Charter; a pessoa roda `aifw intake approve` depois.
- Specs aceitas, por delta:
  - `claude-subagents`: modifica `REQ-SUBAGENTS-CASCADE`, `REQ-SUBAGENTS-DELEGATION` e `REQ-SUBAGENTS-INSTALL` para a cascata e os cinco papéis do ADR-0048; remove `REQ-SUBAGENTS-NESTING` (ADR-0048 item 4: o aviso de aninhamento saiu do código).
  - `task-assessor`: modifica `REQ-ASSESSOR-COMPLEXITY-PATH` para o caminho no formato `L2-SAFE` e o `aifw-executor` chamado com `model: opus` em L3 CRITICAL, no lugar do `aifw-senior`.
- `docs/decisions/ADR-0050-*.md`, `CHANGELOG.md`, e a conferência de testes e docs que citem o texto alterado (varredura feita: nenhum teste cita o título do §13; `docs/authority.md` linha 46 continua verdadeira).

## Non-goals

- Mexer em código, hook, gates ou schemas.
- Reescrever os outros requisitos de `claude-subagents` que citam a cascata antiga só de passagem (ver "Questões em aberto" no design).
- Aprovar o Charter: é decisão humana (`aifw intake approve`).
- Restaurar qualquer forma de exceção temporária.

## Acceptance

- `CONSTITUTION.md` não contém "Break-glass" nem "Waivers e exceções"; §9 e §13 têm o texto acima, e o §13 mantém a linha da preferência estética.
- `README.md` princípio 6 tem o texto novo.
- `.aifw/charter.yaml` não contém "conformance evals".
- Depois do archive, `.aifw/specs/current/` deixa de descrever `aifw-planner`, `aifw-lead`, `aifw-worker`, `aifw-senior` e `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` como parte da cascata; os nomes só aparecem como negação ("não cita…") ou como lista dos aposentados.
- O teste `tests_python/test_assessor_active.py` teve uma asserção corrigida (causa raiz: `"hook " in f` casava com o aviso "aifw-hook is not on PATH"; agora `f.startswith("hook ")`).
- `REQ-SUBAGENTS-CASCADE`, `-DELEGATION` e `-INSTALL` descrevem os cinco papéis e a cascata L1/L2/L3 por FAST/SAFE/CRITICAL, conferidos contra `python/aifw/assessment.py`, `python/aifw/claude.py` e `templates/claude/agents/`.
- `REQ-SUBAGENTS-NESTING` não existe mais nas specs aceitas.
- `REQ-ASSESSOR-COMPLEXITY-PATH` cita o formato `L2-SAFE` e `model: opus` em L3 CRITICAL.
- O ADR-0050 existe, liga ADR-0047 e ADR-0048, traz RFC (motivação, alternativas, riscos) e diz que a Constituição passa a refletir a remoção.
- `aifw spec validate`, `aifw spec analyze`, `aifw spec sync --dry-run` e `aifw validate --change cleanup-removed-features --write` sem bloqueios; a suíte de testes passa; revisão independente aprovada.
