# Proposal — Regras de trabalho do projeto no AIFW

## Intent

Issue PRAC-18. As regras de trabalho que o usuário definiu no projeto do Claude Projects e na memória passam a vir do próprio AIFW, para valerem em qualquer projeto que use o AIFW, e não só no repositório do aifw.

## Scope

- `spec.multica` opcional no `aifw.yaml` (schema `project-manifest`): `workspace`, `project`, `mergerAgentId`, `conflictAgentId` e `cli` (padrão `multica`).
- Skill `aifw-workflow` (template): nova seção "Trabalho com a Multica", aplicada só com `spec.multica`: issue em Em andamento ao começar, nunca A fazer com trabalho rodando; ao abrir o PR, Em revisão e, no mesmo passo, atribuir ao Merger (exceto L3 CRITICAL), comentar o link do PR e criar o wakeup de conflito do `conflictAgentId`. Regras gerais: o "sim" ao plano autoriza commit, push da branch e PR; nada de push na branch padrão nem desligar a assinatura de commits; responder no idioma de `spec.locale`; depois de um merge, lembrar `git pull` e `aifw claude enable`, e `uv tool install --force .` só quando o projeto é o próprio aifw.
- `templates/claude/projects-instructions.md` (`aifw claude projects`): troca "O merge é sempre do usuário" pela regra do Merger quando há `spec.multica` e inclui o acompanhamento na Multica e o lembrete pós-merge genérico.
- Este repositório: `spec.multica` com workspace `praction`, projeto `AIFW` e os ids do Merger e do Craude.
- ADR-0071, `docs/claude-code.md`, `docs/merger.md` (rollback), CHANGELOG e testes.

## Non-goals

- Nenhuma chamada à Multica em código Python: as regras são instruções da skill; o agente usa a CLI ou o MCP da Multica.
- Não muda o hook nem as permissões.
- Não instala nem configura os agentes Merger e Craude na Multica.

## Acceptance

- `aifw.yaml` com `spec.multica` completo valida; com chave desconhecida ou id vazio é recusado; sem o bloco continua válido.
- A skill instalada por `aifw claude enable` traz a seção da Multica com as regras acima e diz que, sem `spec.multica`, ela não se aplica.
- `aifw claude projects` não diz mais que o merge é sempre do usuário e traz o lembrete pós-merge genérico.
- Testes do repositório passam e `aifw validate --change project-work-rules` passa.
