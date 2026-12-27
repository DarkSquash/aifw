# ADR-0063: Liberar `claude -p --chrome` no hook

- Status: accepted; alterado em parte pelo [ADR-0096](ADR-0096-hook-acts-not-mentions.md)
- Date: 2026-12-13
- Impact: L2
- Change: `claude-print-chrome`
- Amends: ADR-0037 (que negava todo `claude -p` pelo shell do agente)

## Contexto

Sessões abertas pelo Claude Projects não recebem o Claude in Chrome. Para delegar uma tarefa de navegador (por exemplo, gerar imagem no Google Flow pelo Brave), a sessão precisa rodar `claude -p --chrome "..."`. O hook negava todo `claude -p`/`--print` como forja de aprovação, porque `claude -p "sim"` abre uma sessão cujo `UserPromptSubmit` recebe um texto escolhido pelo agente.

A aprovação, porém, só é gravada para o pedido feito pela mesma sessão (`requested_here`, dono em `approval_owner`, ADR-0037). Uma sessão nova tem outro `session_id` e não aprova nem cancela nada. O caminho real de autoaprovação é reusar a sessão que pediu: `--continue`, `--resume`, `--session-id`, `--fork-session`, `--from-pr`. O outro risco é a sessão filha rodar sem o hook (`--bare`, `--safe-mode`, `--restricted`, `--settings`, `--setting-sources`, ou as variáveis `CLAUDE_CODE_SIMPLE` e `CLAUDE_CODE_SAFE_MODE` no comando) ou com permissões ampliadas (`--permission-mode`, `--dangerously-skip-permissions`, `--allow-dangerously-skip-permissions`). A lista segue a CLI do Claude Code instalada (conferida na 2.1.346) e deve ser revista quando a CLI ganhar flags que pulam hooks ou configurações do projeto.

## Decisão

1. Em `forges_prompt` (`python/aifw/shell.py`), `claude` com `-p`/`--print` continua sendo forja, exceto quando traz `--chrome` e nenhuma das flags acima (comparação exata ou prefixo `--flag=`). A lista fica na constante `CLAUDE_PRINT_BLOCKERS`.
2. Sem `--chrome`, nada muda: `claude -p sim` segue negado.
3. Não muda como a aprovação é gravada.

## Alternativas descartadas

- Liberar todo `claude -p`: abre o texto de resposta ao agente sem necessidade; o uso pedido é só delegar navegador.
- Analisar flags curtas combinadas (`-pc`): o hook protege contra engano, não contra um agente hostil.

## Consequências

- A sessão filha usa o Chrome/Brave real da pessoa, com os logins dela, e pode agir em sites (enviar, publicar). Ela roda sob o mesmo hook do projeto, e em `-p` um "ask" vira recusa porque não há quem responda. O prompt da filha é escolhido pelo agente, então ela faz o que o agente mandar dentro dessas regras.
- Resíduo: flags curtas combinadas (`-pc --chrome`) não são detectadas.

## Rollback

Reverter o commit: a regra volta a negar todo `claude -p`.
