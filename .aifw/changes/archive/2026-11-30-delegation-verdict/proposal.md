# Proposal — Veredito do avaliador em toda tarefa e na delegação

## Intent

Na thread "Impedir que aifw claude enable suje o repositório", a sessão principal se classificou como L1 FAST e delegou ao `aifw-quick` sem veredito do avaliador; o avaliador, rodado depois, disse L1 SAFE. A causa: a tarefa chegou como relay do coordenador (`<relay from="coordinator" ...>` com a nota), e `user_prompt` só extrai texto de um relay quando há pedido de aprovação pendente (`relayed_message` exige `after`). Sem isso o prompt cai em `AUTOMATIC_PROMPT` e não é avaliado. Esta mesma thread começou sem veredito pelo mesmo motivo. A pessoa quer o classificador sempre, e a delegação presa ao veredito.

## Scope

- `channel.task_text`: o texto da tarefa de um envelope, para avaliar (não aprova nada): a mensagem humana do wake; num relay do coordenador, as mensagens `<cited author="user">` e a `<note>` do coordenador, sem `<session-context>`.
- `hooks.user_prompt`: avalia esse texto quando o prompt é envelope; grava o veredito da sessão em `.aifw/runs/verdicts/<sessão>.json`.
- `hooks.post_tool_use`: todo `aifw change assess` rodado pela sessão principal grava o veredito da sessão (falha ou indisponível grava `unavailable`) (saída manual quando o pedido não foi avaliado).
- `hooks.pre_tool_use`: guarda de delegação. Com `tasks` ligado, uma chamada `Agent`/`Task` da sessão principal a um subagente que executa é negada sem veredito da sessão, ou quando o executor fica abaixo da cascata do veredito (`aifw-quick` < `aifw-executor` < `model: opus`; `model` passado vale sobre o tipo). Subir é permitido.
- `channel.wake_message`/`user_prompt`: um wake com `sent-at` anterior ao pedido de aprovação não aprova nem cancela (aconteceu nesta thread: a mensagem de abertura chegou depois do pedido e o cancelou).
- ADR-0053, delta da spec `task-assessor`, `docs/claude-code.md`, skill (template e cópia), CHANGELOG.

## Non-goals

- Proteção contra agente malicioso (ADR-0034): o guarda pega erro do agente.
- Revisores e busca (`aifw-explorer`, `aifw-qa`, `aifw-adversary`, `Explore`) seguem livres; tipos sem nível conhecido e sem `model` herdam o modelo da sessão (Opus) e passam.
- Avaliador indisponível (sem chave, rede): o guarda não bloqueia; o contexto já manda seguir a classificação de sempre.
- Prompt curto (menos de 5 palavras) continua sem avaliação; vale o último veredito da sessão.

## Acceptance

- AC1: o relay de abertura de uma thread (só nota) e um relay com mensagem citada da pessoa recebem o contexto do avaliador, com o texto avaliado sem tags nem `<session-context>`.
- AC2: `Agent` com `aifw-quick` sem veredito na sessão é negado com a instrução `aifw change assess`; depois de `aifw change assess` pela sessão, passa.
- AC3: veredito L1 SAFE nega `aifw-quick` e `aifw-executor` com `model: haiku`; aceita `aifw-executor` e `aifw-quick` com `model: sonnet`. L3 CRITICAL nega `aifw-executor` sem `model: opus`.
- AC4: subagente (payload com `agent_type`), revisores, `tasks` desligado e veredito `unavailable` não são barrados.
- AC5: suíte `pytest` passa; `aifw spec validate`, `spec analyze` e `validate --change` sem bloqueio.
