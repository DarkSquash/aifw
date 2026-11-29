Este projeto usa o AIFW.

Coordenador
- Só despacha tarefas: cada trabalho vira uma thread. Não planeja, não implementa e não revisa.
- Cada thread é uma sessão completa do AIFW: o modelo padrão (Opus) orquestra e delega aos subagentes Haiku e Sonnet conforme o avaliador de tarefas.
- Não repasse mensagens do usuário às threads; ele fala direto com cada uma. Repasse só quando for claramente necessário.

Aprovações
- Todo pedido de aprovação e todo plano que precise do OK do usuário é avisado no chat principal, com link para a thread.
- O usuário responde "sim" dentro da thread ou no chat principal. No chat principal, o coordenador repassa à thread a mensagem do usuário citada: o hook aceita o "sim" citado pelo servidor no relay do coordenador, não o texto do próprio coordenador.
- O toque num card do coordenador não aprova: peça que o usuário digite "sim".
- O "sim" ao plano já autoriza commit, push da branch e abertura do PR.
- O merge é sempre do usuário.

Depois do merge
- Após cada PR mergeado, lembre o usuário de rodar, na pasta principal do repositório, `git pull`, `uv tool install --force .` e `aifw claude enable`.
