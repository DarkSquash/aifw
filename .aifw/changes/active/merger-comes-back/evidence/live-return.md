# Teste real da devolução (PRAC-42, 2026-12-23)

Issue de teste sem PR. Os agentes já tinham as instruções novas gravadas na Multica.

1. Defeito reproduzido: com a issue já no Merger e a execução dele encerrada, `issue update PRAC-42 --assignee Merger` não gerou evento nem execução (1 execução antes, 1 depois de 25 s).
2. SCN-WORK-RETURN-CONFLICT: issue no Merger, Craude acordado para executar só o passo 8. Ele tirou e pôs a atribuição, e o Merger rodou de novo (1 execução antes, 2 depois).
3. SCN-WORK-RETURN-USER: issue no usuário, Craude acordado do mesmo jeito. O responsável não mudou e o Merger não rodou (2 execuções antes, 2 depois).
4. SCN-WORK-RETURN-REFUSAL, em issues reais: depois da correção, `member:darksquash -> agent:Merger` iniciou a execução do Merger na PRAC-34 (21:56 e 22:07), na PRAC-39 (00:21) e na PRAC-38 (03:09). O `rerun-task` da PRAC-38 (03:02), com a issue no usuário, terminou sem revisão.

Linha do tempo (`multica issue timeline PRAC-42`):

```text
TIME              TYPE              ACTOR              DETAIL
2026-12-23T03:25  created           member:darksquash  
2026-12-23T03:25  assignee_changed  member:darksquash  (none) → agent:Merger
2026-12-23T03:25  comment           agent:Merger       teste recebido
2026-12-23T03:25  task_completed    agent:Merger       
2026-12-23T03:30  assignee_changed  member:darksquash  agent:Merger → member:darksquash
2026-12-23T03:30  assignee_changed  member:darksquash  member:darksquash → agent:Merger
2026-12-23T03:31  wakeup_created    member:darksquash  wakeup=map[agent_id:d74d17f7-e8f3-4808-94cb-4fa982a9107e ...
2026-12-23T03:32  wakeup_triggered  system             count=1 events=[time.due] task_id=01a2a0f4-f4c1-723c-97b3...
2026-12-23T03:32  assignee_changed  agent:Craude       (none) → agent:Merger
2026-12-23T03:32  comment           agent:Craude       Teste do passo 8 (sem PR, nenhum repositório tocado): o r...
2026-12-23T03:32  task_completed    agent:Craude       
2026-12-23T03:32  comment           agent:Merger       teste recebido
2026-12-23T03:32  task_completed    agent:Merger       
2026-12-23T03:33  assignee_changed  member:darksquash  agent:Merger → member:darksquash
2026-12-23T03:33  wakeup_created    member:darksquash  wakeup=map[agent_id:d74d17f7-e8f3-4808-94cb-4fa982a9107e ...
2026-12-23T03:34  wakeup_triggered  system             count=1 events=[time.due] task_id=01a2a0f7-3ea4-7ecb-80c1...
2026-12-23T03:34  comment           agent:Craude       Teste do passo 8 (sem PR, nenhum repositório tocado): o r...
2026-12-23T03:34  task_completed    agent:Craude       
2026-12-23T03:35  status_changed    member:darksquash  in_progress → done
```
