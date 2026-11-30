# Design — Veredito do avaliador em toda tarefa e na delegação

## Context

`user_prompt` usa `person_message` para achar as palavras da pessoa, que só lê um relay quando há aprovação pendente (o horário do pedido filtra citações velhas). Para avaliar a tarefa esse filtro não serve: a nota do coordenador é a tarefa. E não havia ligação entre o veredito e a chamada `Agent`.

## Approach

1. `channel.task_text(prompt)`: wake → `wake_message`; relay que casa `RELAY` e tem `<relay from="coordinator">` antes da `<note>` → texto das `<cited author="user">` mais o corpo da `<note>`, sem `<session-context>`, unidos por linha em branco; qualquer outro → `None`. Só para avaliação; a aprovação continua em `person_message`.
2. `user_prompt`: `task = relayed if relayed is not None else (task_text(raw) or prompt)`; `is_request(task)` e `assess` como hoje. Depois de avaliar, grava `{at, status, path, id}` em `.aifw/runs/verdicts/<sessão>.json` (gitignored).
3. `post_tool_use`: um comando shell `aifw change assess` sem `agent_type` no payload grava no mesmo arquivo. Só conta o próprio comando no início de uma linha de comando (depois do início ou de `;&|(` ou quebra de linha, com atribuições de ambiente, caminho, `python -m aifw`, `uv run aifw` ou `uvx aifw` opcionais, como `REQUEST_APPROVAL`); um `grep`, `git log --grep` ou `git commit -m` que só citam o texto não mexem no veredito. Saída JSON com `status: recorded` → o veredito; `status: unavailable` (ou outro) ou comando que falhou → `{status: unavailable, reason}`; comando que deu certo sem saída JSON (por exemplo `--help`) → nada muda, o veredito anterior fica. Assim o comando que a negação manda rodar sempre destrava, e um uso que não avalia não apaga o veredito.
4. `pre_tool_use`: `reviewer_change(...) or session_edit(...) or delegation_gap(root, payload)`. `delegation_gap` devolve o motivo da negação quando: ferramenta `Agent`/`Task`, sem `agent_type`, `assessment.active(root)`, `subagent_type` fora de `FREE_AGENTS`; e (a) sem arquivo de veredito e `assessment.blocker(assessment.settings(root))` sem motivo (o avaliador pode responder) → pede `aifw change assess --task "..." --diff`; ou (b) `status` recorded e nível escolhido < exigido. Nível escolhido: `model` (haiku 1, sonnet 2, opus 3, por substring) senão `AGENT_RANK` (`aifw-quick` 1, `aifw-executor` 2); desconhecido → não barra. Exigido: FAST fora de L3 → 1; L3 CRITICAL → 3; resto → 2 (mesma regra de `execute_rule`).

## Decisions

- Veredito por sessão, último vence: um pedido novo substitui o anterior; respostas curtas não apagam.
- Indisponível ou bloqueado não bloqueia: o guarda não pode exigir o que o serviço não dá. `aifw change assess` grava o resultado (falha ou status diferente de `recorded` vira `unavailable`; sucesso sem JSON não muda nada), e sem arquivo de veredito o guarda só nega se o avaliador puder responder (sem chave, modo desligado, allowlist ou classificação que barram → passa).
- Fica em `pre_tool_use` (precisa da sessão), não em `item_findings`.

## Risks and rollback

- Sessões abertas antes da atualização não têm arquivo de veredito e são negadas na primeira delegação até rodar `aifw change assess`; a mensagem diz o comando.
- Sessões paralelas na mesma pasta têm arquivos separados por `session_id`.
- Rollback: reverter o commit; o arquivo em `.aifw/runs/verdicts/` fica inerte.
