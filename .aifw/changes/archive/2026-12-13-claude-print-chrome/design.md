# Design — Liberar claude -p --chrome no hook

## Context

A trava existe porque `claude -p "sim"` abre uma sessão cujo `UserPromptSubmit` recebe um texto escolhido pelo agente. A aprovação, porém, só é gravada para o pedido feito pela mesma sessão (`requested_here`, dono em `approval_owner`). Uma sessão nova tem outro `session_id` e não aprova nem cancela nada. O caminho real de autoaprovação é reusar a sessão que pediu: `--continue`, `--resume`, `--session-id`, `--fork-session`, `--from-pr`. O outro risco é a sessão filha rodar sem o hook (`--bare`, `--safe-mode`, `--restricted`, `--settings`, `--setting-sources`, ou as variáveis `CLAUDE_CODE_SIMPLE` e `CLAUDE_CODE_SAFE_MODE` no comando) ou com permissões ampliadas (`--permission-mode`, `--dangerously-skip-permissions`, `--allow-dangerously-skip-permissions`).

## Approach

Em `forges_prompt`, `claude` com `-p`/`--print` continua forja, exceto quando tem `--chrome` e nenhuma flag da lista acima (comparação exata ou prefixo `--flag=`), na constante `CLAUDE_PRINT_BLOCKERS`. As variáveis são procuradas no comando inteiro: `segment_requests` marca o segmento `claude -p --chrome` com `chrome_print`, e `analyze` nega os marcados quando `CLAUDE_SKIP_ENV` aparece em qualquer parte do comando (cobre `export ...;` e `VAR=1 bash -c "..."`). Sem `--chrome`, nada muda.

## Decisions

- Liberação estreita, só com `--chrome`, como pedido: o uso é delegar navegador. ADR-0063.
- Não analisar flags curtas combinadas (`-pc`): o hook protege contra engano, não contra um agente hostil. Fica registrado como risco.

## Risks and rollback

- Risco que sobra: a sessão filha usa o Chrome/Brave real da pessoa, com os logins dela, e pode agir em sites (enviar, publicar). Ela roda sob o mesmo hook do projeto, e em `-p` um "ask" vira recusa porque não há quem responda. O prompt da filha é escolhido pelo agente, então ela faz o que o agente mandar dentro dessas regras.
- Flags curtas combinadas (`-pc --chrome`) não são detectadas.
- Rollback: reverter o commit; a regra volta a negar todo `claude -p`.
