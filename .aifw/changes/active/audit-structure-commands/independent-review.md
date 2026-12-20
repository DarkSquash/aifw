# Revisão independente — audit-structure-commands

Estado revisado: `64e9ca8..e45d6ba`. A rodada 1 (`64e9ca8..d91a465`) está em `evidence/independent-review-1.md`: a segurança não achou defeito provado e o adversário reprovou com um achado, corrigido no commit `e45d6ba`. Na rodada 2 só o adversário reviu, com o diff desde a rodada anterior. O modelo externo (Neon) não respondeu em nenhuma chamada; os revisores revisaram por conta própria. As seções abaixo foram devolvidas pelos revisores na resposta e transcritas pelo orquestrador.

## Security

Modelo: Claude (fallback); conversation_id: n/a (o Neon estava fora do ar, revisão feita sem `agy`)

Revisão da rodada 1, sobre `64e9ca8..d91a465`; o texto completo, com o que foi verificado, está em `evidence/independent-review-1.md`.

- A divisão do `hooks.py` foi conferida por AST: nenhuma função sumiu, e só mudaram as funções que a proposta lista.
- As regras novas só deixam o hook mais restritivo, como pretendido: `writes: denied` nega antes da allowlist, classificação desconhecida vale `restricted`, `tasks.yaml` ilegível mantém orquestração e escopo, a pasta `.git` fora da raiz é negada, vereditos antigos são apagados sem abrir nada.
- `claude disable` e `impasse close` são negados pelo hook no shell do agente e passam pela checagem de terminal na CLI.
- 16 testes próprios em pastas temporárias e 255 testes do repositório passaram.

### Achados

Nenhum achado provado.

### Ressalvas (sem prova, não reprovam)

1. `hook explain --file` sem `--tool` respondia `allow`: é o achado do adversário, corrigido em `e45d6ba`.
2. `impasse.close_case` fica fora de `shell.APPROVAL_CODE`; um script escrito de propósito para chamá-la resolve um impasse sem ser marcado como aprovação. Fora do modelo de ameaça (ADR-0034, ADR-0037).
3. A conversão de `/tmp` usa o diretório temporário do processo do hook; se `TEMP` ou `TMPDIR` diferirem do que o Git Bash monta, o hook cai em "opaco", como antes.
4. A pasta `.git` fora da raiz é negada em qualquer caminho, inclusive num repositório de teste em pasta temporária. Impacto baixo.
5. Corrigir o `tasks.yaml` ilegível de uma mudança aprovada agora pede confirmação. É pergunta, não negação.
6. `dataClassification` digitado errado passa a negar mais coisas; é o comportamento pretendido (A4) e o motivo cita o valor.

Não verificado pelo revisor: a suíte completa, o caminho no Linux fora o teste unitário, e o `aifw claude disable` de verdade num terminal.

## Adversário

Modelo: Claude (fallback); conversation_id: n/a (o Neon estava fora do ar, revisão feita sem `agy`)

Rodada 2, sobre a correção `d91a465..e45d6ba` (`python/aifw/cli.py`, `docs/cli-reference.generated.md`, `tests_python/test_structure_commands.py`), conferida contra REQ-HOOK-EXPLAIN e o A9.

### Achado 1 da rodada 1: fechado

- A correção: `explain` usa `args.tool or ("Bash" if args.command else "Edit")`. Com só `--file`, a chamada é avaliada como `Edit`.
- Prova: teste próprio em pasta temporária que compara `hook explain --file <caminho>` com o que o hook real decide (`hooks.pre_tool_use` com payload `Edit`, e também `Write`), para `.aifw/runs/x.jsonl`, `.git/hooks/pre-commit`, o arquivo de configuração do Claude Code em `.claude/`, `.aifw/policies/permissions.yaml`, `a.py` e `docs/x.md`, com caminho relativo e absoluto. Os três primeiros dão `deny` e os outros três `allow`, iguais ao hook real em todos os casos.
- `--command` sem `--tool` continua avaliado como `Bash`; `git push origin main` dá `ask`.
- Os 8 testes de `explain` e da ajuda de `impasse decide` passaram. A documentação está coerente com a correção.

### Ressalvas 1 e 2 da rodada 1: tratadas

- `--input` malformado (`tool_input` em texto ou lista, `tool_name` ausente ou numérico) sai com erro do AIFW e código 1, sem traceback.
- A ajuda de `impasse decide` e de `--reject` cita a rejeição, e a referência da CLI foi regenerada.

### Achados novos

Nenhum.

### Ressalvas (sem prova de defeito)

1. `tool_input` vazio no `--input` vira `{}` e o comando devolve `allow`, em vez de recusar a entrada. O hook real faz a mesma normalização, então o resultado bate com o do hook.
2. `--command` e `--file` juntos: o comando avalia só o `--command`, sem avisar. Já era assim antes da correção.

Nenhum achado provado; a revisão segue para o próximo revisor. O revisor não rodou a suíte completa nem testou no Linux.
