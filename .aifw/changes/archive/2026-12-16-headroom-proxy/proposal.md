# Proposal — Headroom opcional no aifw claude enable

Issue: PRAC-6 (Multica).

## Intent

Permitir ligar o headroom (proxy local de compressão de contexto, Apache-2.0) ao Claude Code de um projeto com AIFW, de forma explícita e reversível, para medir o ganho de tokens com e sem ele.

## Scope

- `aifw claude enable --headroom on` grava `ANTHROPIC_BASE_URL` (o proxy, padrão `http://127.0.0.1:8787`) e `ENABLE_TOOL_SEARCH=true` no `env` de `.claude/settings.local.json`, só com o `headroom` no PATH e o proxy respondendo em `/health`; acrescenta o arquivo ao `.gitignore`.
- `aifw claude enable --headroom off` remove as duas chaves, só se tiverem os valores gravados pelo AIFW.
- Sem a opção, o `enable` não toca no headroom.
- `aifw claude check` avisa quando o headroom está ligado e o proxy não responde (com ele parado, toda chamada do Claude Code no projeto falha).
- Docs (`docs/claude-code.md`), CHANGELOG, referência da CLI e ADR.

## Non-goals

- Instalar o headroom ou o proxy persistente: é o `uv tool install "headroom-ai[all]"` e o `headroom install apply` da própria ferramenta, rodados pela pessoa.
- `headroom wrap claude`: só vale para o `claude` aberto no terminal, não para o app desktop.
- Configurar `~/.claude/settings.json` (todos os projetos) ou regra nova no hook.

## Acceptance

- Com proxy respondendo, `--headroom on` grava as duas chaves sem apagar outras do arquivo; repetir não muda nada.
- Sem `headroom` no PATH, ou com o proxy fora, ou com `ANTHROPIC_BASE_URL` ou `ENABLE_TOOL_SEARCH` de outro valor já presente, nada é gravado e o resultado diz por quê; o `enable` termina com sucesso.
- `--headroom off` remove só as duas chaves com os valores do AIFW, deixando as outras intactas (se uma delas já existia com o mesmo valor antes do `on`, sai junto).
- `claude check` relata o proxy parado só quando o headroom está ligado no projeto.
- Testes novos passam e a suíte existente continua verde.
