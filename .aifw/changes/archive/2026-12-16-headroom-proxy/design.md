# Design — Headroom opcional no aifw claude enable

## Context

O headroom intercepta as chamadas do Claude Code à API quando `ANTHROPIC_BASE_URL` aponta para o proxy local. `headroom wrap claude` faz isso só para o processo `claude` que ele mesmo abre no terminal; o app desktop (aba Code), que é como o usuário trabalha, só pega a variável de um arquivo de settings. O próprio headroom configura `~/.claude/settings.json` (`wrap vscode-claude`, `install apply --target claude`), o que vale para todos os projetos. Com a variável gravada e o proxy parado, as chamadas falham (fail closed).

## Approach

- Nova função `enable_headroom(root, state)` em `python/aifw/claude.py`, no molde de `enable_graphify`: devolve uma linha para a chave `headroom` do resultado e nunca levanta.
- `on`: exige `shutil.which("headroom")` e `GET <url>/health` com status 200 (timeout curto, `urllib`, sem dependência nova). Lê `.claude/settings.local.json` (malformado: não sobrescreve, devolve aviso), recusa se `env.ANTHROPIC_BASE_URL` já existe com outro valor, grava as duas chaves, acrescenta `.claude/settings.local.json` ao `.gitignore` com `ignore_local_logs`.
- `off`: remove `ANTHROPIC_BASE_URL` e `ENABLE_TOOL_SEARCH` só quando têm os valores do AIFW; apaga `env` vazio e o arquivo se ficar `{}`.
- `cli.py`: opção `--headroom {on,off}` em `claude enable`, padrão ausente (nada muda).
- `check_project`: se `env.ANTHROPIC_BASE_URL` de `settings.local.json` é o do AIFW e `/health` falha, finding com o comando para subir o proxy ou desligar.
- URL fixa `http://127.0.0.1:8787` (padrão do headroom). shortcut: porta fixa; quando alguém usar outra porta, aceitar `--headroom-url`.

## Decisions

- Escopo do projeto em `settings.local.json` (local e fora do git), não `settings.json` versionado (cada máquina tem ou não o proxy) nem `~/.claude` (afetaria todos os projetos).
- Opt-in explícito, ao contrário do graphify: o proxy fica no caminho de todo o tráfego da API, e parado ele derruba o Claude Code no projeto.
- ADR-0066.

## Risks and rollback

- Proxy parado com o headroom ligado: o Claude Code falha no projeto. Mitigação: `on` só grava com `/health` ok; `claude check` avisa; `aifw claude enable --headroom off` desfaz.
- Todo o tráfego passa pelo proxy (dados ficam locais segundo o headroom; não auditado aqui).
- Rollback: `aifw claude enable --headroom off`, ou apagar as duas chaves de `.claude/settings.local.json`; reverter o commit remove a opção.
