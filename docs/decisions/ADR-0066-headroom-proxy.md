# ADR-0066: Headroom opcional no `aifw claude enable`

- Status: accepted; item 1 revisto pelo [ADR-0070](ADR-0070-headroom-default-on.md)
- Date: 2026-12-16
- Impact: L2
- Change: `headroom-proxy`

## Contexto

Issue PRAC-6. O headroom é um proxy local que comprime o contexto das chamadas do Claude Code à API quando `ANTHROPIC_BASE_URL` aponta para ele. `headroom wrap claude` só vale para o `claude` aberto no terminal, não para o app desktop; o app só lê a variável de arquivos de settings. O próprio headroom grava em `~/.claude/settings.json`, o que afeta todos os projetos. Com a variável gravada e o proxy parado, toda chamada do Claude Code falha.

## Decisão

1. `aifw claude enable --headroom on|off`, opt-in: sem a opção o `enable` não toca no headroom nem faz requisição.
2. `on` grava `ANTHROPIC_BASE_URL=http://127.0.0.1:8787` e `ENABLE_TOOL_SEARCH=true` no `env` de `.claude/settings.local.json` (local, fora do git), só com `headroom` no PATH, `/health` respondendo 200 e sem `ANTHROPIC_BASE_URL` ou `ENABLE_TOOL_SEARCH` de outro valor no arquivo; acrescenta o arquivo ao `.gitignore`. `off` remove só as chaves com os valores do AIFW.
3. `aifw claude check` avisa quando o headroom está ligado e o proxy não responde.
4. Sem regra nova no hook e sem mudança em `~/.claude`.

## Alternativas descartadas

- `~/.claude/settings.json`: afetaria todos os projetos, inclusive os sem proxy.
- `.claude/settings.json` versionado: cada máquina tem ou não o proxy.
- Ligar por padrão como o graphify: o proxy fica no caminho de todo o tráfego e, parado, derruba o Claude Code no projeto.

## Consequências

- Porta fixa 8787; outra porta exige editar o arquivo à mão até existir `--headroom-url`.
- Todo o tráfego passa pelo proxy (dados locais segundo o headroom; não auditado aqui).

## Rollback

`aifw claude enable --headroom off`, ou apagar as duas chaves de `.claude/settings.local.json`; reverter o commit remove a opção.
