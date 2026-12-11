# ADR-0061: Remover os comandos de roteamento FAST/WORK/BRAIN

- Status: accepted
- Date: 2026-12-10
- Impact: L2
- Change: `remove-routing-commands`
- Amends: ADR-0003 e ADR-0032 (tabela `.aifw/routing.yaml` e sua ativação), ADR-0037 (roteamento sempre ligado por `route explain`) e ADR-0052 (texto da regra `routing.eval-before-automation`)

## Contexto

`aifw route explain|status|eval` classificam uma tarefa em FAST, WORK ou BRAIN (haiku, sonnet, opus) pela tabela `.aifw/routing.yaml`. Desde o ADR-0048, quem escolhe o modelo no Claude Code é o avaliador de tarefas, com a cascata de complexidade e risco e os subagentes por papel. Nem o hook, nem os subagentes, nem os gates chamam `aifw route`; a skill só o cita como alternativa ao avaliador. A tabela virou uma segunda classificação sem consumidor.

`classify_change` e `derive_signals`, em `routing.py`, continuam em uso: o avaliador os chama para o piso de risco do diff, e o `change classify` também.

## Decisão

1. Remover os três comandos, `OPERATIONS`, `ALIASES`, `route_task`, `load_routing`, `routing_state` e `evaluate_routing_cases`, o schema `routing.schema.json`, a suíte `evals/routing/`, o `.aifw/routing.yaml` do repositório e do scaffold e o runbook de regressão de roteamento.
2. `classify_change`, `derive_signals` e `changed_files` ficam em `routing.py`. `suggestedRoute` continua na saída do `change classify` por ser JSON público.
3. `.aifw/routing.yaml` sai de `CONTROL` no hook: nada mais lê o arquivo (mesmo critério do ADR-0047).
4. A regra `routing.eval-before-automation` vira `delegation.capability-ceiling`, só com o teto de capacidade dos subagentes, que continua valendo.
5. `REQ-AUTONOMY-ROUTING` deixa de citar `route explain` e passa a afirmar que os comandos não existem.

## Alternativas descartadas

- Manter `route explain` como "deprecated": preserva código, testes e texto sem uso.
- Mover `classify_change` e `derive_signals` para `assessment.py`: só troca o import, com risco de ciclo com `cli.py`.
- Tirar `suggestedRoute` agora: quebra o contrato do `change classify` e as fixtures de paridade, fora do escopo do card.

## Consequências

- Script ou CI que rode `aifw route ...` falha com erro de argparse; a nota em `docs/migrations.md` diz para remover a chamada.
- `.aifw/routing.yaml` de projetos adotados fica inerte e sem proteção do hook. Pode ser apagado à mão.
- Resíduo: `suggestedRoute` e `change classify --complexity` ainda falam em FAST/WORK/BRAIN.

## Rollback

Reverter os commits e rodar `aifw claude enable --no-graphify` e `aifw resolve build`. `docs/cli-reference.generated.md` e `PROJECT_MAP.md` voltam com o revert ou são regenerados com `scripts/generate_cli_reference.py` e `aifw map build`.
