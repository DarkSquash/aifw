# Trabalho com a Multica

Lido antes de `gh pr create`, e ao começar o trabalho, em projeto com `spec.multica` no `aifw.yaml`; sem ele, ignore este arquivo.

- Crie a issue no workspace `spec.multica.workspace`, projeto `spec.multica.project` (CLI em `spec.multica.cli`, padrão `multica`, ou o MCP da Multica) e ponha em Em andamento ao começar. Nunca deixe issue em A fazer com trabalho rodando.
- Ao abrir o PR, no mesmo passo: ponha a issue em Em revisão; atribua-a ao agente `spec.multica.mergerAgentId` (exceto L3 CRITICAL, que fica com a pessoa; também não atribua ao Merger quando o `change.yaml` da mudança tem `metadata.level: L3` ou há dúvida sobre o nível: fica com a pessoa); comente o link do PR na issue; crie o wakeup de conflito (vale também para L3 CRITICAL): `<cli> issue wakeup create <ISSUE> --agent-id <conflictAgentId> --until-pr conflicts --mode continuous --expires-in 720h --instruction "O PR vinculado entrou em conflito com a branch padrão. Resolva seguindo suas instruções."`.
- O Merger mergeia por squash e comenta o porquê; as instruções dele estão em `docs/merger.md`.
- Ao entregar o PR ao Merger, acompanhe o PR com o monitor de PR e avise na conversa, sem a pessoa perguntar, assim que o Merger decidir: mergeado; recusado, com o motivo (e comece já a corrigir); ou L3 CRITICAL, que fica com a pessoa. O Merger publica o veredito como review do PR (`docs/merger.md`), que é o que acorda o monitor.
