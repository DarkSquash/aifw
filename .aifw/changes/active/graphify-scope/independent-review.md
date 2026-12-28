# Revisão independente: graphify-scope

Fechamento sobre o HEAD 8e54003 (com a main do PR 89). A revisão completa da rodada 1 está em `evidence/independent-review-1.md`. As seções Security e Adversário resumem o que o agente principal repassou; o QA não leu os relatórios deles.

## Security

Rodada 1: nenhum achado provado.
Ressalva aceita: `.graphifyignore` ou `.gitignore` como symlink interno, comportamento que já existe na main.

## Adversário

Achou um defeito em `ignore_local_logs`: a negação regravada sem exclusão nova anulava uma linha da pessoa. Corrigido com teste (b2f69be).
A conferência da própria correção corria em paralelo a este fechamento e não está registrada aqui.

## QA

### Correções conferidas

- Defeito do adversário: corrigido em `python/aifw/common.py`. A negação presente só é regravada se uma exclusão entrou antes dela; `test_present_negation_is_not_rewritten_without_a_new_exclusion` cobre o caso. A sonda de precedência repetida dá os mesmos resultados da rodada 1, e os chamadores de `.gitignore` seguem sem negações.
- `.claude/settings*.json`: código, `.graphifyignore`, proposta, delta, ADR-0103 e `docs/claude-code.md` concordam. Com o `_is_ignored` do graphify instalado, `settings.json` e `settings.local.json` saem; skill e subagente da pessoa ficam.
- R1: os passos do aifw saíram de "Atualizar o ambiente local" para "Desenvolver o próprio AIFW" no HOW_TO_USE; não sobrou referência ao título antigo.
- R2 e R3: ADR-0103 e `docs/migrations.md` dizem quando o grafo é refeito e como as negações valem.
- R5: a regra do `aifw-security` cita os módulos que o hook usa para ler ou julgar comandos.
- R6 e R7: `aifw-qa.md` sem o tempo da suíte, `docs/cli.md` sem "Profiles Web", frase do ADR-0103 corrigida e `design.md` preenchido.
- Merge do PR 89: as duas entradas do CHANGELOG ficaram, e os ADR-0103 e ADR-0104 não colidem.

### Testes

`tests_python/test_graphify_default.py` e `tests_python/test_project_work_rules.py`, 2 workers: 46 passed (rodados duas vezes). Na primeira saiu um aviso "Current thread's C stack trace" antes do resultado, que não se repetiu.

A pedido, não rodei `aifw validate` nem a suíte: o validate final roda depois deste arquivo, e é ele que vale para o gate `tests`. O da rodada 1 falhou só por tempo; a suíte em três partes deu 3281 passed, antes destas correções e do merge do PR 89.

### Ressalvas que restam

- O `enable` não refaz o grafo se as linhas já vieram pelo git ou se o `--force` falhou antes; a saída é `graphify update . --force` (documentado). A frase do CHANGELOG "refaz uma vez" vale quando o `enable` acrescenta as linhas.
- Uma exclusão anterior da pessoa só do Charter ou só das specs é desfeita pelas negações acrescentadas (documentado no ADR-0103).
- `--force` segue o `.gitignore` e dispensa a trava contra grafo menor (aceita; leitura do código do graphify, não testada).
- Nenhum teste protege a linha de hook do `aifw-security.md` nem o padrão `settings*.json` em si: os testes comparam com `GRAPH_EXCLUDED`.
- `evidence/graph-scope.txt` é anterior à correção e ainda mostra `.claude/settings.json`.
- Smell, só juízo: `ignore_local_logs` já não descreve o que a função faz.

Resultado: aprovado com ressalvas
