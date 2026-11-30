# Threat model — Veredito do avaliador em toda tarefa e na delegação

Modelo de ameaça do ADR-0034: o hook protege contra erro do agente, não contra agente que falsifica de propósito.

- Ameaça: a sessão principal se autoclassifica abaixo do avaliador e delega a um modelo mais fraco. Mitigação: o guarda compara a escolha com o veredito gravado pelo hook.
- Ameaça: tarefa chega por envelope (wake ou relay) e não é avaliada. Mitigação: `task_text` extrai a tarefa de wake e relay do coordenador.
- Ameaça: texto da política do coordenador sai da máquina. Mitigação: `<session-context>` removido, `redact` e corte em 4000 caracteres como hoje; a avaliação só roda com `openrouter` na allowlist e classificação não confidencial.
- Ameaça: o guarda trava o trabalho. Mitigação: indisponível, revisores, subagentes e tipos sem nível passam; a negação diz o comando que destrava.
- Fora do escopo: editar `.aifw/runs/verdicts/` à mão ou rodar `aifw change assess` com tarefa falsa.
