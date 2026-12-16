## Adversário

Rodada 2, a de correção. Escopo: confirmar se A1 e A2 da rodada 1 (`evidence/independent-review-1.md`) foram corrigidos e se as correções causaram alguma regressão. Revisei `headroom_up` e `enable_headroom` em `python/aifw/claude.py`, `tests_python/test_headroom.py` e `specs/claude-headroom.delta.yaml`, além do proposal, do ADR-0065 e de `docs/claude-code.md`, que dependem dessas regras.

Verificação:
- Suíte completa (`PYTHONPATH=python python -m pytest tests_python`): 1304 testes passaram.
- Rodei de novo os testes adversariais da rodada 1 (`C:\Users\DarkSquash\AppData\Local\Temp\claude\s\872917586369\scratchpad\adv\test_adv_headroom.py`), que usam sockets reais e alguém na porta respondendo `SSH-2.0-OpenSSH_9.6`. Os 5 passam; antes, 4 falhavam.
- Fiz uma sonda real no proxy do usuário na porta 8787 com `HTTP_PROXY=http://127.0.0.1:1` definido: `headroom_up` devolve True. O `ProxyHandler({})` novo de fato ignora o proxy do sistema para o loopback, o que resolve a ressalva da rodada 1.

### A1: corrigido

`headroom_up` agora também captura `http.client.HTTPException` (`BadStatusLine`, `LineTooLong`, `IncompleteRead`). O `enable --headroom on` com algo que não fala HTTP na porta termina com sucesso, sem gravar nada e com o motivo na chave `headroom`. O `claude check` relata a finding em vez de terminar com traceback. A spec passou a cobrir esse caso em REQ-HEADROOM-ON ("resposta que não é HTTP em /health conta como proxy fora do ar") e em SCN-HEADROOM-ON-REFUSED. O teste `test_non_http_answer_counts_as_proxy_down` cobre o enable e o check com a `headroom_up` real. Não encontrei regressão.

### A2: corrigido no caso provado

Agora o `on` recusa quando o `ENABLE_TOOL_SEARCH` tem outro valor (`f"{key} already set to another value: left untouched"`), do mesmo jeito que já fazia com `ANTHROPIC_BASE_URL`. O cenário da rodada 1 (`"false"`, depois `on` e `off`) deixa o arquivo igual, e `test_off_restores_user_enable_tool_search` passa. O caso `other-tool-search` foi incluído em `test_on_refused_leaves_file_untouched`. REQ-HEADROOM-ON e SCN-HEADROOM-ON-REFUSED da spec delta mencionam a recusa.

### Ressalvas (sem reprovação)

- Ainda há uma perda que a spec aceita. Se o `ENABLE_TOOL_SEARCH: "true"` (ou o `ANTHROPIC_BASE_URL` igual ao do AIFW) já estava no arquivo antes do `on`, o `off` o remove. REQ-HEADROOM-OFF permite isso ("só quando têm os valores que o AIFW grava"), e foi a saída 1 proposta na rodada 1. O texto do Acceptance do proposal, porém, continua absoluto ("deixa o arquivo como antes do `on`", `proposal.md` linha 27).
- Documentação incompleta:
  - O Acceptance do proposal (linha 26) lista os motivos de recusa sem citar o `ENABLE_TOOL_SEARCH` com outro valor.
  - O ADR-0065, decisão 2 (linha 15), diz apenas "sem outro `ANTHROPIC_BASE_URL` no arquivo".
  - O `docs/claude-code.md` já está correto.
- O teste `garbage_proxy` substitui `build_opener` por um falso, então não testa o `ProxyHandler({})`. Esse comportamento só foi confirmado pela sonda manual acima.

## QA

Perfil: completo (L2 CRITICAL), com adversário já rodado. Conferi o diff atual da árvore de trabalho, não só os relatórios.

### Critérios de aceitação (proposal.md) e cenários (spec delta)

| Critério / cenário | Evidência |
|---|---|
| ON grava as duas chaves, preserva outras, é idempotente, `.gitignore` recebe a linha (SCN-HEADROOM-ON) | `tests_python/test_headroom.py::test_on_writes_keys_keeps_others_and_is_idempotent`; código em `enable_headroom` (`python/aifw/claude.py`). Rodei o arquivo: 12 passed. |
| ON recusado: sem headroom no PATH, /health falhando, `ANTHROPIC_BASE_URL` ou `ENABLE_TOOL_SEARCH` de outro valor, settings malformado ou não-dict; arquivo byte a byte igual, enable com sucesso, motivo na chave `headroom` (SCN-HEADROOM-ON-REFUSED) | `test_on_refused_leaves_file_untouched` (6 casos parametrizados, compara bytes e `status == "enabled"`) |
| Resposta não HTTP em /health conta como proxy fora | `test_non_http_answer_counts_as_proxy_down` (usa o `headroom_up` real; cobre enable e check). A parte do `ProxyHandler({})` só tem a sonda manual do adversário, sem teste. |
| OFF remove só chaves com valores do AIFW, apaga `env` vazio e o arquivo vazio, preserva o resto (SCN-HEADROOM-OFF) | `test_off_restores_content_and_enable_without_option_is_inert`, `test_off_deletes_file_when_empty_and_keeps_foreign_values` |
| Enable sem `--headroom` não lê/grava o settings.local.json nem chama o proxy | mesmo teste: `proxy.calls == []` e bytes iguais; no código, `headroom is not None` guarda a chamada |
| `claude check` avisa só com headroom ligado e proxy parado; sem ele, sem requisição (SCN-HEADROOM-CHECK) | `test_check_warns_only_when_on_and_proxy_down`, `test_check_tolerates_malformed_local_settings` |
| Suíte existente continua verde | `evidence/tests.txt`: 1304 passed. A rodada 2 do adversário reproduziu 1304. |

Os cenários da spec delta têm cobertura. O `traceability.yaml` aponta os quatro para `evidence/tests.txt` (TEST-HEADROOM).

### Gates (rodei na árvore atual)

- `python -m ruff check python tests_python scripts setup.py`: All checks passed.
- Sintaxe dos dois módulos alterados (`compileall` equivalente): ok. O `aifw validate --change headroom-proxy` também listou o typecheck como pass.
- `cli-docs`: `docs/cli-reference.generated.md` é idêntico ao que `render()` gera hoje (comparei por `render()`, sem rodar o gerador, que escreve). Bate com a opção `--headroom {on,off}` no `cli.py`.
- `aifw secrets scan`: pass, sem findings.
- Não rodei de novo a suíte completa (2 min); confio no `tests.txt` e na reprodução do adversário. Rodei só `tests_python/test_headroom.py`.

### Documentação e artefatos derivados

- `docs/claude-code.md`: seção Headroom coerente com o código (condições, porta fixa, risco, `check`).
- `CHANGELOG.md`: entrada em "Adicionado" com ADR-0065.
- `docs/decisions/ADR-0065-headroom-proxy.md`: contém `ENABLE_TOOL_SEARCH` na decisão 2, então o ressalvas de documentação do adversário sobre o ADR já foi corrigido no diff atual. O Acceptance do `proposal.md` não foi conferido novamente (artefato de intenção; veja ressalva).
- `docs/cli-reference.generated.md`: atualizado (ver gate).
- `tasks.yaml` lista `docs/decisions/README.md`, mas esse arquivo não existe no repositório e nenhum índice de ADR referencia o 0064 ou 0063. Não há nada a atualizar; a entrada em `paths` é inócua.

### Eixo Standards

Não achei violação de padrão documentado. Smell é questão de juízo:
- Possível Mysterious Name: `ours_` em `enable_headroom` (nome com sublinhado final, sem motivo; algo como `present` diz mais).
- `check_project` relê e valida `settings.local.json` por conta própria, enquanto `enable_headroom` faz o mesmo com mais cuidado: duplicação pequena e tolerável, e os testes cobrem o malformado.
- O comentário `shortcut:` sobre a porta fixa segue o formato do repositório.

### Eixo Spec

Nenhum requisito faltando ou parcial, nenhum comportamento a mais. O `off` não exige headroom no PATH nem proxy, o que é o desejado para desligar. Sem requisito que pareça implementado, mas esteja errado.

### Ressalvas (não bloqueiam)

1. O Acceptance do `proposal.md` ainda diz que `off` "deixa o arquivo como antes do on" de forma absoluta, mas a própria frase seguinte e REQ-HEADROOM-OFF admitem que uma chave igual preexistente sai junto. Já registrado pelo adversário; a spec manda.
2. Sem teste que exercite o `ProxyHandler({})` (só sonda manual).
3. `tasks.yaml` ainda está com `status: pending` e o `traceability.yaml` com artefatos `planned`; o agente principal deve atualizar antes de arquivar.
4. Nome `ours_`.

Resultado: aprovado com ressalvas
