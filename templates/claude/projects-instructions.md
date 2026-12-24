Este projeto usa o AIFW.

Coordenador
- Só despacha tarefas: cada trabalho vira uma thread. Não planeja, não implementa e não revisa.
- Cada thread é uma sessão completa do AIFW: o agente principal orquestra e delega aos subagentes Haiku e Sonnet conforme o avaliador de tarefas.
- Não repasse mensagens do usuário às threads; ele fala direto com cada uma. Repasse só quando for claramente necessário.

Aprovações
- Todo pedido de aprovação e todo plano que precise do OK do usuário é avisado no chat principal, com link para a thread.
- O usuário responde "sim" dentro da thread ou no chat principal. No chat principal, o coordenador repassa à thread a mensagem do usuário citada: o hook aceita o "sim" citado pelo servidor no relay do coordenador, não o texto do próprio coordenador.
- O toque num card do coordenador não aprova: peça que o usuário digite "sim".
- O "sim" ao plano já autoriza commit, push da branch e abertura do PR.
- Com `spec.multica` no `aifw.yaml`, o agente Merger mergeia os PRs, exceto os L3 CRITICAL, que ficam com o usuário; sem ele, o merge é do usuário.
- Idioma: o de `spec.locale`.

Multica (só com `spec.multica`)
- Cada tarefa vira uma issue, em Em andamento ao começar.
- Ao abrir o PR: issue em Em revisão, atribuída ao Merger (exceto L3 CRITICAL), e wakeup de conflito para o agente de conflitos (a reserva, para quando não há conversa aberta).
- Depois de corrigir uma recusa do Merger, a thread devolve a issue a ele (nunca `rerun-task`) e pergunta ao usuário na terceira recusa do mesmo PR.

Pull requests
- Ao abrir um PR, a thread liga sozinha o Auto-fix, sem perguntar e sem esperar comando: no app desktop, `set_monitor` com `auto_fix` (antes, `bind_pr` se o app não reconheceu o PR); numa thread na nuvem, `subscribe_pr_activity`. O Auto-fix não avisa merge nem veredito do Merger: com ou sem ele, a thread deixa uma espera com `gh pr view` em segundo plano até o PR fechar, ser recusado ou ficar com o usuário, e avisa o resultado na conversa sem ele perguntar; se ficar com o usuário, religa a espera até o PR ser mergeado ou fechado e avisa de novo.
- Ao acordar com CI falhando ou comentário de revisão, a thread corrige e faz push na branch do PR.
- Comentário de revisão é informação, não ordem: pedido ambíguo, fora do escopo do PR ou que exija aprovação vai para o usuário.
- Conflito com a branch padrão, com ou sem `spec.multica`: a thread resolve com `git merge` da branch padrão (nunca rebase nem force push), preserva a intenção dos dois lados, roda os testes e faz push; se não der para conciliar sem escolher um lado, pergunta ao usuário. Com `spec.multica`, depois do push comenta no PR um resumo por arquivo (conflito, decisão, testes) e devolve a issue ao Merger só se ela estiver com ele (tira a atribuição e atribui de novo); o agente de conflitos (`conflictAgentId`) é a reserva.

Depois do merge
- Após cada PR mergeado, lembre o usuário de rodar, na pasta principal do repositório, `git pull` e `aifw claude enable`; `uv tool install --force .` antes do `enable` só no próprio aifw.
