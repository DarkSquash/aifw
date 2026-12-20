# Revisão independente — audit-structure-commands, rodada 1

Estado revisado: `64e9ca8..d91a465`. Os dois revisores rodaram em paralelo e devolveram a seção na resposta; o orquestrador transcreveu. O modelo externo (Neon) não respondeu em nenhuma das duas chamadas (`no output produced` e timeout de 300 s), então os dois revisaram por conta própria.

## Security

Modelo: Claude (fallback); conversation_id: n/a (o Neon estava fora do ar, revisão feita sem `agy`)

**Escopo revisado:** o diff `64e9ca8..d91a465`, os deltas de spec, A1 a A13 da proposta e o código que o diff toca: os módulos do hook (`hooks.py`, `hook_control.py`, `hook_roles.py`, `hook_session.py`), `shell.py`, `indirect.py`, `permissions.py`, `common.py`, `claude.py`, `impasse.py`, `cli.py`, `assessment.py`, `.aifw/permissions.yaml`, o schema do impasse, o CI e `verify_wheel.py`.

**Como verificou:**

- A divisão em módulos: comparação por AST de cada função e constante de nível de módulo do `hooks.py` da base com os quatro módulos. Nenhuma função sumiu. A única constante que sumiu é `CONTROL`, renomeada para `RUNS_NOTE_PATHS` com o mesmo valor. Só mudaram as funções que a proposta lista: `approved_plans`, `control_target`, `deletes_aifw`, `pattern_files`, `screens_mkdir`, `project_settings`, `item_findings`, `evaluate` (só mensagens), `session_edit` (mensagem), `session_start`, `summarize_runs` e o novo `edit_target`. `ruff check --select F python/aifw/` passa. Não há estado global entre os módulos.
- Testes próprios com pytest, em pastas temporárias, chamando `evaluate` (16 de 16 passaram):
  - `aifw claude disable` é negado nas formas com `--json`, `uv run` e `python -m aifw`. `impasse close` e `impasse decide --reject` também são negados.
  - `aifw hook explain --command "aifw spec approve ..."` não é negado; `claude disable --help` também passa.
  - No Windows, `rm -rf /c/<raiz>/.aifw`, `rm -rf /c/<raiz>` e `rm -rf /c` pedem confirmação. `rm -rf /c/<raiz>/src` passa, como o mesmo comando com caminho relativo.
  - `Edit` em `<fora>/.git/hooks/pre-commit` e no arquivo `.git` da raiz é negado. `Edit` em `.github/...` fora da raiz, em `.gitignore` e numa pasta de rascunho passa.
  - `curl -X POST` para um serviço fora da allowlist continua pedindo confirmação com a política padrão.
  - Um caso de impasse rejeitado volta a `OPEN` e continua congelado. `approved` com valor que não é booleano é recusado.
  - `disable_project` mantém o hook da pessoa e as chaves `permissions` do `settings.json`, e tira todo comando `aifw-hook`.
- Suítes do repositório: `test_structure_*`, `test_hooks`, `test_orchestration`, `test_approved_scope` e `test_hardening` passam (255 de 255). A suíte completa não foi rodada pelo revisor.

**Mudanças que deixam o hook mais restritivo, todas como pretendido:**

- `writes: denied` nega antes da allowlist, e `item_findings` só rebaixa `service-not-allowlisted` para pergunta. Os únicos motivos de negação de `decide_action` são `service-not-allowlisted` e `policy-denies-*`, então nenhum caso antes negado passou a perguntar.
- Classificação de dados desconhecida vale como `restricted`.
- `tasks.yaml` ilegível numa mudança aprovada mantém a orquestração e o escopo, com plano vazio.
- A pasta `.git` fora da raiz é negada.
- Vereditos de sessão com mais de 30 dias são apagados; a falta de veredito faz `delegation_gap` pedir um novo, então nada se abre.

**Mudança que libera, coerente com a divisão:** os três módulos novos entram em `sessionPaths`, como o `hooks.py` de onde saíram.

**Comandos da pessoa:** `claude disable` e `impasse close` entram em `shell.APPROVALS`. O hook nega os dois e a CLI passa por `confirm_human`.

### Achados

Nenhum achado provado.

### Ressalvas (sem prova, não reprovam)

1. `hook explain --file` sem `--tool` avalia como `Bash` e responde `allow` até para arquivo do núcleo fixo. Só informação errada; o hook real continua negando. É o achado 1 do adversário, corrigido depois desta rodada.
2. `impasse.close_case` fica fora de `shell.APPROVAL_CODE`, que lista `apply_human_decision(`. Um script que chame `close_case` e `save_case` resolve um impasse sem ser marcado como aprovação. Exige escrever código de propósito para contornar a regra, fora do modelo de ameaça (ADR-0034, ADR-0037).
3. A conversão de `/tmp` usa o `tempfile.gettempdir()` do processo do hook. Nesta máquina é a mesma pasta que o Git Bash monta como `/tmp`. Se `TEMP` ou `TMPDIR` diferirem entre os dois ambientes, o hook pode ler outro arquivo; sem arquivo no lugar convertido, cai em "opaco", como antes.
4. A pasta `.git` fora da raiz é negada em qualquer caminho, não só no checkout principal: um `Edit` no `.git` de um repositório de teste numa pasta temporária passa a ser negado. Impacto baixo.
5. Corrigir o `tasks.yaml` ilegível de uma mudança aprovada agora pede confirmação (`widens_plan` não lê o arquivo e responde verdadeiro). É pergunta, não negação.
6. `dataClassification` digitado errado passa a negar mais coisas (leituras e escritas externas fora da allowlist, e o avaliador para de enviar). É o comportamento pretendido (A4); o motivo cita o valor inválido.

Não verificado pelo revisor: a suíte completa, o caminho no Linux fora o teste unitário, e o `aifw claude disable` de verdade num terminal.

## Adversário

Modelo: Claude (fallback); conversation_id: n/a (o Neon estava fora do ar e a revisão foi feita sem o `agy`)

**Escopo revisado:** o diff `64e9ca8..d91a465` (código, testes e docs), os quatro deltas de spec e os critérios A1 a A13. Para o A1, comparação por AST com conferência de cada diferença: só mudaram corpos que os itens 2 a 12 pedem. Os 30 testes de `test_structure_*.py` passaram.

### Achado 1: `aifw hook explain --file <caminho>` sem `--tool` devolve `allow` para um arquivo que o hook nega (severidade média)

- **Onde:** `python/aifw/cli.py`, em `explain`, na linha `tool, cwd = args.tool or "Bash", args.cwd`. Com só `--file`, a chamada avaliada vira `Bash` com `file_path`, e o `evaluate` não acha nada a objetar.
- **Spec:** REQ-HOOK-EXPLAIN diz que o comando "deve mostrar a decisão do hook para uma chamada (allow, ask ou deny)". O A9 pede o mesmo.
- **Uso documentado que leva ao erro:** `docs/claude-code.md`, a skill `aifw-workflow` e o CHANGELOG ensinam `--file <caminho>` sem `--tool`.
- **Cenário:** projeto iniciado e `aifw hook explain --file .aifw/runs/x.jsonl` (o mesmo vale para `.git/hooks/pre-commit` e para o registro de aprovação de uma mudança). Esperado: `deny`, que é o que o hook decide para um `Edit` nesses arquivos. Observado: `allow`. Com `--tool Edit --file ...` sai `deny`.
- **Por que os testes não pegam:** o teste do comando só usa `--tool Edit --file a.py`.
- **Impacto:** o hook real continua negando, então não há contorno. Mas o comando informativo diz o contrário do hook no uso que a doc e a skill ensinam.

### Conferências sem achado

- A6 (Git Bash): desligando a conversão, `rm -rf /c/<raiz>` e `rm -rf /c/<pai>` deixam de pedir confirmação, e `python /tmp/<script>` passa a ser liberado. Os testes do diff provam o que dizem.
- Flags no estilo do cmd (`/s`, `/q`, `/f`): o analisador já as tira dos alvos de `rd` e `del`; não chegam à conversão.
- `hook explain` rodado pelo agente: o hook não nega nem pergunta, mesmo quando o `--command` contém uma aprovação ou `aifw claude disable`.
- sec-4: `item_findings` só rebaixa `service-not-allowlisted` para pergunta; os outros tipos dão o mesmo resultado de antes.
- hooks-6: mudança aprovada com `tasks.yaml` ilegível mantém a orquestração (nega) e o escopo (pergunta). Editar o próprio `tasks.yaml` quebrado agora pede confirmação, coerente com o ADR-0039.

### Ressalvas (sem prova de defeito)

1. `aifw hook explain --input` com `tool_input` que não é objeto deve sair com traceback. Não reproduzido; fora da spec.
2. O texto de ajuda de `impasse decide` ainda diz "approving the proposed change", e o de `--reject` é só "reject".
3. `disable` tira as chaves do headroom comparando pelo valor; uma chave igual que a pessoa já tinha também sai. Efeito prático nulo.
4. O `/tmp` do Git Bash é convertido para `tempfile.gettempdir()`; se divergirem, o script não é achado. Nesta máquina coincidem.
5. Não conferido no Linux; o caso POSIX só é coberto pelo teste unitário com `windows=False`.

Resultado: reprovado
