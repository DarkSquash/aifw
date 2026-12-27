# Revisão independente: Hook com menos bloqueios por engano

As rodadas anteriores estão em `evidence/independent-review-1.md` a `independent-review-5.md`, e a primeira do QA em `evidence/independent-review-6-qa.md`.

## Security

Modelo: Claude (fallback; o `agy` esgotou 600 s). Rodada 1 reprovada (S1 a S4). Rodada 2, commit 65ef892: S1 a S4 fechados em 1.224 comandos e 122 variantes, nenhum achado provado. O código mudou depois disso, nas correções das rodadas 2 a 5 e da primeira rodada do QA, e o `aifw-security` não reviu essas correções.

## Adversário

Rodadas 1 a 3 com Claude (fallback); 4 e 5 com gemini-4-neon-high. As cinco terminaram com achado provado. Os da rodada 5 (A, B e C) e a ressalva dela foram corrigidos depois, com testes, e o adversário não reviu essa última correção.

Decisão da pessoa em 26/12, depois da rodada 4: uma quinta conferência, sem sexta. O que ficasse mais fraco que a main seria corrigido, as formas raras seriam registradas como limite no ADR-0096, e o trabalho seguiria para o QA.

## QA

Rodada 2, commit 3609d57. Escopo: o diff desde 933887e e os achados Q1 e Q2 da rodada 1. HEAD e `main` (ea5c07e, árvore inteira) comparados por teste pytest meu, fora do projeto.

**Veredito: os achados estão fechados e não há defeito novo provado. A reprovação é só pelo gate `tests`, vermelho por tempo.**

### Q1: fechado

`ForEach`, `Foreach`, `foreach ($f In ...)`, `FOREACH ($F IN ...)`, a lista de dois itens, `@(...)` e o corpo em várias linhas são negados ao revisor em HEAD, como na `main`. Os testes `CASE_TEMP_DENY` e `CASE_TEMP_PASS` de `tests_python/test_hook_acts.py` cobrem o caso.

### Q2: fechado

O ADR-0096 lista o ADR-0025 e o ADR-0072 em "Altera", e a entrada do ADR-0072 no CHANGELOG não lançado diz que o revisor grava pelo Write ou pelo shell. O que o ADR-0096 afirma sobre o ADR-0025 confere: `os.system('aifw spec approve x')` em `python -c` é negado pela `main` e passa em HEAD, e o comando direto segue negado. É o comportamento da proposta, agora registrado.

### Correção da rodada 1

Na tabela da rodada 1 escrevi que, nas formas do achado B, a `main` "só pergunta". Estava errado: o teste extraiu só `python/` da `main`, que sem as políticas apenas pergunta nas ações da sessão principal. Com a árvore inteira, a `main` deixa passar `cp "/tmp/backup (1)/settings.json" .claude/` e HEAD nega, como o adversário tinha dito. As linhas de revisor e a conclusão sobre HEAD não mudam.

### Suíte e gates

- `aifw validate --change hook-less-strict --write --json`, uma vez: saída 2, `blocked`. O único bloqueio foi `tests`. Passaram `build`, `cli-docs`, `context-integrity`, `independent-review`, `lint`, `manifest`, `project-map`, `secret-scan`, `session-conformance` e `typecheck`. O `evidence/validation.json` registra o `independent-review` com o veredito que estava escrito naquele momento ("aprovado com ressalvas"), anterior à falha do gate `tests`.
- O gate corta a saída em 2000 caracteres e não nomeia a falha. Rodei a mesma suíte uma vez depois, sem outra execução minha em paralelo: 1 falha, 3218 passaram, 8min12. Falhou `tests_python/test_indirect_code.py::test_scripts_calling_scripts_many_times_stay_fast`, por tempo (3,1 s para um limite de 3 s). É a suíte rodada depois, não a execução do gate, cuja lista de falhas não pude ler.
- O mesmo teste passa sozinho (1,5 s). Ele mede `analyze` sobre scripts de shell, e a mudança não toca esse caminho: `indirect.py` é igual ao da `main`, e em `shell.py` mudaram só `READ_ONLY` e a leitura de código Python/JavaScript. Atribuo à carga da máquina.
- Para aprovar basta o gate `tests` passar com o mesmo código; nenhuma correção é pedida.

### Ressalvas (não reprovam)

- A entrada nova do CHANGELOG ("altera ADR-0037, ADR-0038, ADR-0054 e ADR-0063") não cita o ADR-0025 e o ADR-0072, que o ADR-0096 agora lista.
- Pela leitura do código, sem teste: com `exit` sem diferenciar maiúsculas em `hook_control.py`, `cd <temp> || Exit 1; touch a` passa ao revisor também no bash, onde `Exit` não existe e o `touch` rodaria na pasta atual se o `cd` falhasse. É forma que ninguém escreve por engano.
- Seguem da rodada 1: `traceability.yaml` aponta só para `test_hook_acts.py`; `[`, `[[` e `test-path` em `READ_ONLY` sem menção em proposta, ADR ou CHANGELOG; ADR-0037, 0038, 0054 e 0063 sem a nota no `Status`; `foreach` interpretado em `hook_roles` e `for` em `hook_control`.

Resultado: reprovado
