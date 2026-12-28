# Design — Skills obrigatórias por tipo de tarefa

## Context

O hook do aifw só roda em projeto com `aifw.yaml`. Das pastas de projeto do usuário, só o próprio aifw o tem; as demais são quase todas Flutter. Uma regra dentro do `aifw-hook` não alcançaria o trabalho de tela dele. As mudanças PRAC-67 e PRAC-73 também alteram o hook do aifw.

## Approach

- Módulo novo `python/aifw/skill_gate.py`, com o comando `aifw-skills`, separado do `aifw-hook`.
- `SessionStart` imprime a tabela. `PreToolUse` em `Skill` registra a skill carregada por sessão e agente. `PreToolUse` em `Edit`, `Write` e `Agent` aplica as regras; em `Bash` e `PowerShell`, só para `gh pr create` e `aifw spec request-approval`, com o filtro `if` do hook para não pesar nos outros comandos.
- O pedido do subagente é lido da transcrição dele (`subagents/agent-<id>.jsonl`). Formato interno do Claude Code: se não puder ser lido, o passo é liberado.
- Plugins contam pelo nome com ou sem prefixo.

## Decisions

- Uma fonte só: a tabela do hook, sem cópia no `CLAUDE.md`.
- Falha aberta: é uma guarda contra esquecimento, não contra má-fé.
- As sete skills de processo que contradizem ou repetem o aifw foram removidas pelo usuário. A linha da `writing-plans` na tabela diz para ignorar a passagem final dela para `executing-plans` e `subagent-driven-development`: no aifw, executa a cascata; fora dele, a própria sessão ou subagentes.
- ADR-0100.

## Risks and rollback

- Custo de contexto: cerca de 10 mil tokens na primeira tela editada por agente. `Skills: nenhuma (motivo)` dispensa um ajuste pequeno.
- Latência de um processo por edição: medida em 2026-12-28 no PC do usuário, com outras sessões abertas, cerca de 0,4 s por edição sem pacote (mediana de 6, duas vezes: 389 e 463 ms), dos quais 0,2 s são só o Python abrir.
- Rollback: `enabled: false` na tabela desliga na hora, e o próximo `aifw claude install` tira o bloco do `settings.json` (a atualização automática o recolocaria se fosse só apagado à mão). Nenhum dado é migrado.
