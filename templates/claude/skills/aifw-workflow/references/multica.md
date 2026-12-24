# Trabalho com a Multica

Lido antes de `gh pr create`, e ao começar o trabalho, em projeto com `spec.multica` no `aifw.yaml`; sem ele, ignore este arquivo.

- Crie a issue no workspace `spec.multica.workspace`, projeto `spec.multica.project` (CLI em `spec.multica.cli`, padrão `multica`, ou o MCP da Multica) e ponha em Em andamento ao começar. Nunca deixe issue em A fazer com trabalho rodando.
- Ao abrir o PR, no mesmo passo: ponha a issue em Em revisão; atribua-a ao agente `spec.multica.mergerAgentId` (exceto L3 CRITICAL, que fica com a pessoa; também não atribua ao Merger quando o `change.yaml` da mudança tem `metadata.level: L3` ou há dúvida sobre o nível: fica com a pessoa); comente o link do PR na issue; crie o wakeup de conflito (vale também para L3 CRITICAL): `<cli> issue wakeup create <ISSUE> --agent-id <conflictAgentId> --until-pr conflicts --mode continuous --expires-in 720h --instruction "O PR vinculado entrou em conflito com a branch padrão. Resolva seguindo suas instruções."`.
- Conflito com a branch padrão: quem resolve é você, a sessão que abriu o PR (`SKILL.md`); o agente de conflitos (`conflictAgentId`) é a reserva, para quando não há conversa aberta, e só resolve se o PR seguir em conflito na rechecagem de 30 minutos. Depois do push, comente no PR um resumo por arquivo (conflito, decisão, testes que rodaram). Devolva a issue ao Merger só se ela estiver com ele (`assignee_id`): `<cli> issue assign <ISSUE> --unassign` e depois `<cli> issue assign <ISSUE> --to-id <mergerAgentId>`; confira que ela voltou a ele e, se não, repita a segunda chamada. Com outra pessoa ou sem responsável (recusa em correção, L3 CRITICAL, dúvida de nível), não mude a atribuição por causa do conflito.
- O Merger mergeia por squash e comenta o porquê; as instruções dele estão em `docs/merger.md`.
- Ao abrir o PR, e de novo a cada push de correção, deixe esta espera rodando em segundo plano (`run_in_background`), com ou sem Auto-fix e também quando o merge é da pessoa: o Auto-fix não avisa merge nem o veredito do Merger. Ela só lê o GitHub e termina com PR fechado ou mergeado, recusa, "fica com o usuário", conflito ou CI falhando; ligue-a de novo se terminar com "fica com o usuário" (para avisar o merge da pessoa), sem nada disso ou interrompida.

  ```bash
  pr=<pr>
  q='[.state,([.reviews[]|select(.body|startswith("Merger: aprovado")|not)]|length),.mergeable=="CONFLICTING",any(.statusCheckRollup[];.conclusion=="FAILURE")]|map(tostring)|join(" ")'
  v() { gh pr view $pr --json state,reviews,mergeable,statusCheckRollup --jq "$q"; }
  b="OPEN $(v | cut -d' ' -f2) false false"
  for i in $(seq 1 480); do s=$(v); [ -n "$s" ] && [ "$s" != "$b" ] && break; sleep 60; done; echo "$s"
  ```

- Ao acordar por qualquer motivo com PR aberto, confira primeiro `gh pr view <pr> --json state,reviews` e avise na conversa, sem a pessoa perguntar: mergeado; recusado, com o motivo (e comece já a corrigir); ou L3 CRITICAL, que fica com a pessoa.
- Recusado, a issue volta à pessoa. Depois de enviar a correção com os testes passando, comente na issue o que corrigiu e ponha-a em Em revisão. Confira o responsável (`<cli> issue get <ISSUE> --output json`, `assignee_id`): se a issue ainda estiver com o Merger, tire a atribuição antes (`<cli> issue assign <ISSUE> --unassign`), porque atribuir a quem já é o responsável não o acorda. Então atribua-a ao `mergerAgentId` (`<cli> issue assign <ISSUE> --to-id <mergerAgentId>`), sem usar `rerun-task`: o Merger encerra se a issue não for dele. Não devolva L3 CRITICAL, `metadata.level: L3` nem PR com dúvida de nível. Na terceira recusa do mesmo PR, pare e pergunte à pessoa; conte os reviews do PR cujo corpo começa com `Merger: recusado`, seja qual for o estado ou o autor (`gh pr view <pr> --json reviews`), não pela memória.
