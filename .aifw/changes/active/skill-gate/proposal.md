# Proposal — Skills obrigatórias por tipo de tarefa

## Intent

Desde 5 de outubro, 72 das 92 skills do usuário nunca foram usadas. Subagentes com uma skill citada no pedido carregaram alguma em 87 de 123 casos; sem citação, em 13 de 121. O usuário pediu que o uso seja obrigatório, não sugerido.

## Scope

- Uma tabela única em `~/.claude/skill-packs.yaml` (tarefa, skills, gatilhos), criada de um template do aifw e editada só pelo usuário depois disso.
- Um hook do usuário, `aifw-skills`, registrado em `~/.claude/settings.json` por `aifw claude install`. Vale em todo projeto, com ou sem `aifw.yaml`.
- No início da sessão, o hook mostra a tabela, só com as skills instaladas.
- A tabela tem três modos: exigida (com gatilho), sugerida (o Claude carrega sozinho, como a `wizard`) e lembrada (só a pessoa pode digitar; o Claude lembra o comando na hora certa).
- Antes de editar um arquivo ou rodar um passo coberto por um gatilho, a sessão ou o subagente precisa ter carregado as skills do pacote.
- Antes de delegar a um subagente que edita, o pedido precisa da linha `Skills: a, b` ou `Skills: nenhuma (motivo)`; o subagente só edita depois de carregar as skills citadas.
- `mudancas.md`: em L2 CRITICAL e L3, o plano segue a `writing-plans`, gravado na pasta da mudança, com execução pela cascata do aifw.
- `REQUIRED_SKILLS` e `HOW_TO_USE.md` sem as skills removidas (`grill-me`, `design-mobile-apps` e as demais).
- Script `scripts/skill_usage.py`, que conta o uso nas sessões gravadas.

## Non-goals

- Mudar `hooks.py`, `hook_session.py`, `hook_control.py`, `shell.py` ou a cascata.
- Verificar se o agente seguiu o conteúdo da skill; o hook só prova que ela foi carregada.
- Detectar arquivo escrito pelo shell.

## Acceptance

1. Editar um arquivo de tela sem as skills do pacote é negado, e a mensagem cita as que faltam; depois de carregá-las, passa.
2. Delegar ao `aifw-executor` sem a linha `Skills:` é negado; com ela, passa, e o subagente só edita depois de carregar as citadas.
3. Uma skill não instalada não é exigida, e o agente é avisado.
4. Depois de duas negações iguais do mesmo agente, o passo é liberado e registrado, para nunca travar o trabalho.
5. Erro do próprio hook, tabela ausente ou inválida libera o passo e avisa.
6. `aifw claude install` não duplica nem apaga hooks existentes do usuário e não sobrescreve a tabela editada.
