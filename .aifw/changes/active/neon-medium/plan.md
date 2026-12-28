# Neon em reasoning médio: plano

**Goal:** o Neon roda em `gemini-4-neon-medium` neste repositório e no padrão dos outros projetos.
**Spec:** `proposal.md`, `design.md` e `specs/cascade-roles.delta.yaml` desta pasta.

## Tarefa única (`aifw-executor`)

- [ ] Em `tests_python/test_cascade_new_roles.py`, trocar todo `gemini-4-neon-high` por `gemini-4-neon-medium`; rodar o arquivo e ver falhar os testes dos invólucros e do manifesto.
- [ ] Fazer a mesma troca em `aifw.yaml`, `templates/claude/agents/aifw-adversary.md`, `templates/claude/agents/aifw-security.md` e `docs/claude-code.md` (ali, "Neon High" vira "Neon Medium"). Não tocar em `effort: high`.
- [ ] Criar `docs/decisions/ADR-0107-neon-medium.md` no formato do ADR-0106 (Impact L2, Change `neon-medium`, PRAC-80, revê em parte o ADR-0069) e citar a revisão do item 4 na linha Status do ADR-0069.
- [ ] Acrescentar a entrada no topo de `### Alterado` do `CHANGELOG.md`.
- [ ] Rodar `pytest tests_python/test_cascade_new_roles.py` (tudo passa) e `git grep gemini-4-neon-high` (só ADR-0069, ADR-0107, CHANGELOG e `.aifw/changes/`).

## Depois

O `aifw-qa` revisa, a sessão valida, arquiva, faz commit e push e abre o PR.
