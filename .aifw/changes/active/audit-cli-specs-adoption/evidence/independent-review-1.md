# Revisão independente — audit-cli-specs-adoption (rodada 1)

Rodada 1 em paralelo (ADR-0073): `aifw-security` e `aifw-adversary` devolveram a seção na resposta e o orquestrador transcreveu. Diff revisado: `origin/main..76b45de`, sem a pasta da mudança.

## Security

Modelo: Claude (fallback); conversation_id: n/a (o Neon estava indisponível: o `agy` devolveu `no output produced` duas vezes).

Escopo: o diff, os deltas e a proposta (A1 a A19, Non-goals). Cenários rodados numa pasta temporária com o `.venv` do worktree (Python 3.14.7, Windows).

### Achados

**S1. Link de documento com caminho UNC faz o Windows abrir uma conexão de rede antes da checagem "dentro da raiz". Severidade: média.**

- Onde: `python/aifw/context.py`, função `inside`, chamada em `resolve_reference` (com `link=True`) e em `build_index`.
- Cenário: um documento em `docs/` tem um link para `\\servidor.exemplo\share\x.md` (ou a forma com `%5C`). `urlsplit` não vê scheme nem netloc; `Path("docs") / name` vira o caminho UNC absoluto; `inside()` faz `(root / name).resolve()` antes de qualquer teste de caminho absoluto; no Windows, `resolve()` chama o `CreateFileW` no caminho UNC. Resultado: `aifw context check` ou o gate `context-integrity` abre uma sessão SMB com o servidor e envia as credenciais NTLM do usuário; só depois o `is_relative_to` rejeita o link.
- Regressão: na `main`, os links passavam por `safe_path`, que troca `\` por `/` e rejeita caminho absoluto, com drive ou UNC, antes do `resolve()`. Contraria `docs/context-intelligence.md` ("Links externos não são acessados") e REQ-CONTEXT-LINKS.
- Evidência: com `ntpath.realpath` interceptado, os dois links chegam a `realpath` com o caminho UNC; com a regra antiga, `safe_path` levanta `External path rejected.`.
- Correção mínima: em `inside()`, antes do `resolve()`, rejeitar caminho absoluto, com drive ou UNC, como o `safe_path` já faz. Um teste com link UNC.

### Ressalvas (sem prova de exploração; não reprovam)

- `secrets.py`: o scan passou a quebrar linhas só em `\n` (antes `splitlines()`). Num arquivo só com CR, o arquivo inteiro vira uma linha, e um `aifw:allow-secret` esconderia todos os segredos dele. Raro; sem cenário realista de erro do agente.
- `context.py`: o texto cru da referência entra no achado e no resumo do gate. URLs com scheme saem antes; sem caso concreto de vazamento.
- `routing.py`: código de verdade sob `docs/` (um site de documentação com `docs/src/auth.ts`) perde o piso de auth e deploy. Segue a decisão do ADR-0075, e `review_triggers` já excluía documentação do mesmo jeito.
- Conferido sem achado: `gates.run_command` (`shell=False`, `kill_tree`); filtro `OUR_COMMAND` e `hook_events`; `find_root` e `init` aninhado; `CoreDumper`; `apply_mapping`; `scan_history` sem git; `independent-review` ausente como `not-run`; impasse `RESOLVED`.

Não verificado: conexão SMB real (a chamada ao SO foi interceptada); Linux e macOS.

Resultado do Security: reprovado.

## Adversário

Modelo: Claude (fallback); conversation_id: n/a (o Neon não respondeu: o `agy` devolveu `no output produced` duas vezes).

Escopo: eixo Spec. Diff contra os cinco deltas e os critérios A1 a A19. Cada achado reproduzido com um teste direcionado numa pasta temporária, com o `.venv` do worktree.

### Achado 1: `intake set` corta em silêncio o texto de um campo de lista (regressão). Severidade: média.

- Onde: `python/aifw/intake.py`, `parse_charter_value`.
- Spec: REQ-AIFW-INTAKE-TEXT e Scope item 9 (adopt-3).
- Cenário: `aifw intake set --field outcomes --value "Fechar a issue #123 em 1 hora"`. O campo de lista ainda passa pelo YAML, que trata `#123 ...` como comentário; o texto embrulhado vira `outcomes: ['Fechar a issue']`, sem erro.
- Na `main`, o mesmo valor falhava com `Document does not match charter.schema.json`. Antes o comando recusava; agora perde parte do texto sem avisar. Afeta `outcomes`, `audiences`, `constraints`, `scope.in` e `scope.out`.

### Achado 2: `doctor`, `claude check` e `claude enable` quebram com outro `settings.json` mal formado. Severidade: baixa.

- Onde: `python/aifw/claude.py`, `hook_events`: confere `hooks`, evento e lista de objetos, mas não o `hooks` dentro de cada entrada.
- Spec: REQ-HOOK-ENABLE-KEEP-USER.
- Cenário: `.claude/settings.json` com `{"hooks": {"Stop": [{"hooks": null}]}}`. Os três comandos saem com `'NoneType' object is not iterable`, e o `doctor` não entrega o relatório.

### Achado 3: interromper o gate (Ctrl+C) deixa o processo dele rodando (regressão). Severidade: baixa.

- Onde: `python/aifw/gates.py`, `run_command`: com `Popen` + `communicate`, o comando só é encerrado no `TimeoutExpired`. O `subprocess.run` encerrava o filho em qualquer exceção.
- Spec: REQ-AIFW-GATE-TIMEOUT.
- Reprodução: `KeyboardInterrupt` simulado dentro de `communicate()` deixa o filho vivo; com `subprocess.run`, não.

### Ressalvas (sem prova suficiente, não reprovam)

- `human()` usa `APPROVAL_REQUIRED`, que agora sai com 2: um `--by` mal formado sairia com 2, mas é erro de entrada. Não reproduzido.
- Front matter sem `---` de fechamento passou a ser corpo, e os metadados são ignorados sem aviso. Está no CHANGELOG e nos testes, não num delta.
- A regex `auth(?!or(s|ing)?$)` ainda casa `authored` e `authorship`. Fora dos casos de A18.
- No ciclo `stale`, depois `adopt analyze --write` e `adopt apply`, a aprovação se perde mesmo sem nada novo: quem tira é o `analyze`.
- Efeitos de atualização, uma vez só: projetos já adotados ficam `stale` uma vez; documentos em CRLF mostram `DOCUMENT_CHANGED` uma vez.
- A17 não verificado: o hook negou rodar o gerador.

Não feito: suíte completa e Linux.

Resultado do Adversário: reprovado.

## Resultado da rodada

Resultado: reprovado
