## Adversário

Escopo: diff `headroom-proxy` (CHANGELOG, docs/claude-code.md, cli-reference, ADR-0065, `python/aifw/claude.py`, `python/aifw/cli.py`, `tests_python/test_headroom.py`) contra `proposal.md`, `design.md` e `specs/claude-headroom.delta.yaml`. Suíte completa: `PYTHONPATH=python python -m pytest tests_python`, 1302 passaram. Sonda real contra o proxy do usuário em 8787: `headroom_up` devolve True; não há proxy HTTP configurado no ambiente (`getproxies() == {}`).

Testes adversariais (fora do projeto): `C:\Users\DarkSquash\AppData\Local\Temp\claude\s\872917586369\scratchpad\adv\test_adv_headroom.py`, rodados com `PYTHONPATH="python;tests_python" python -m pytest <arquivo>`: 4 falharam, 1 passou.

### A1. Um serviço que não fala HTTP na porta do proxy derruba `enable --headroom on` e `claude check` (severidade: média)

- Onde: `python/aifw/claude.py`, `headroom_up` (`except (OSError, ValueError)`), além do `except (OSError, AifwError)` de `enable_headroom` e da chamada sem proteção em `check_project`.
- Spec: REQ-HEADROOM-ON diz "Em qualquer outro caso não deve gravar nada no settings e o resultado deve trazer a chave headroom dizendo por quê; o enable termina com sucesso". O design diz que a função "devolve uma linha [...] e nunca levanta". REQ-HEADROOM-CHECK pede uma finding quando "o proxy não responde em /health".
- Cenário: a porta 8787 está ocupada por algo que não é HTTP (outro serviço ou um servidor só TLS) e responde, por exemplo, `SSH-2.0-OpenSSH_9.6\r\n`. O `urlopen` levanta `http.client.BadStatusLine`, que herda de `http.client.HTTPException` e não de `OSError`. Por isso nem `headroom_up`, nem `enable_headroom`, nem o `main` da CLI (que trata `AifwError, OSError, ValueError, KeyError, TypeError`) capturam a exceção. O `aifw claude enable --headroom on` termina com traceback, não com sucesso, e sem a chave `headroom`. O `aifw claude check` de um projeto com o headroom ligado também termina com traceback, sem a finding.
- Evidência: `test_headroom_up_never_raises[SSH...]`, `test_enable_on_survives_non_http_listener` e `test_check_survives_non_http_listener` falham com `http.client.BadStatusLine: SSH-2.0-OpenSSH_9.6`.
- Correção sugerida: acrescentar `http.client.HTTPException` ao `except` de `headroom_up`.

### A2. `on` seguido de `off` apaga um `ENABLE_TOOL_SEARCH` que já era do usuário (severidade: baixa)

- Onde: `enable_headroom`. O `on` sobrescreve `ENABLE_TOOL_SEARCH` sem olhar o valor anterior (`{**env, **HEADROOM_ENV}`), e o `off` remove qualquer `ENABLE_TOOL_SEARCH == "true"`.
- Critério: o Acceptance do proposal diz "`--headroom off` deixa o arquivo como antes do `on` (as outras chaves intactas)", e SCN-HEADROOM-OFF diz "O arquivo volta ao conteúdo de antes do on".
- Cenário: `.claude/settings.local.json` contém `{"env": {"ENABLE_TOOL_SEARCH": "false"}}`. O `on` grava `true` e o `off` remove a chave e depois o `env` vazio, o que apaga o arquivo. O valor do usuário se perde. Acontece o mesmo com um `ENABLE_TOOL_SEARCH: "true"` que já existia antes do `on`.
- Evidência: `test_off_restores_user_enable_tool_search` falha, porque o arquivo não existe mais depois do `off`.
- Observação: o enunciado de REQ-HEADROOM-ON e REQ-HEADROOM-OFF, lido ao pé da letra, permite esse comportamento, então o conflito está entre a spec e o critério. Há duas saídas. A primeira é tratar `ENABLE_TOOL_SEARCH` com outro valor como `ANTHROPIC_BASE_URL` (recusar, ou não mexer na chave) e aceitar a perda só no caso `"true"` já existente. A segunda é ajustar o Acceptance e a spec para dizer que o `off` remove a chave por valor.

### Ressalvas (sem reprovação)

- O `off` restaura o conteúdo JSON, não os bytes. `write_json` reescreve o arquivo com indentação de 2 espaços, e um arquivo compacto ou com outra formatação volta reformatado. O teste só compara `json.loads`. Se "conteúdo" no SCN-HEADROOM-OFF quer dizer conteúdo semântico, está conforme.
- `headroom_up` usa os proxies do sistema (`HTTP_PROXY`/registro) também para `127.0.0.1`. Numa máquina com proxy corporativo e sem `NO_PROXY`, o `on` recusaria com "not responding" mesmo com o headroom no ar. Neste ambiente não há proxy, então não consegui provar.
- O `.gitignore` recebe `.claude/settings.local.json` mesmo quando `.claude/` inteiro já está ignorado. É redundante, mas inofensivo.
- Um `ANTHROPIC_BASE_URL` igual ao do AIFW, mas com barra final (`http://127.0.0.1:8787/`), é tratado como "outro valor" e o `on` recusa. Isso é conservador e está dentro da spec.

Resultado: reprovado
