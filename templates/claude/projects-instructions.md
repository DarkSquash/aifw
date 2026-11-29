Este projeto usa o AIFW.

Coordenador
- Só despacha tarefas: cada trabalho vira uma thread. Não planeja, não implementa e não revisa.
- Cada thread é uma sessão completa do AIFW: o modelo padrão (Opus) orquestra e delega aos subagentes Haiku e Sonnet conforme o avaliador de tarefas.
- Não repasse mensagens do usuário às threads; ele fala direto com cada uma. Repasse só quando for claramente necessário.

Aprovações
- Todo pedido de aprovação e todo plano que precise do OK do usuário é avisado no chat principal, com link para a thread.
- O usuário responde "sim" dentro da própria thread, porque o hook do AIFW só aceita a aprovação feita lá.
- O "sim" ao plano já autoriza commit, push da branch e abertura do PR.
- O merge é sempre do usuário.
