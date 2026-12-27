# Revisão independente: Hook com menos bloqueios por engano

> Correção do próprio QA na rodada seguinte: na linha do achado B, a `main` não "só pergunta", ela deixa passar. O teste tinha extraído a main sem as políticas.

As rodadas anteriores estão em `evidence/independent-review-1.md` a `independent-review-5.md`.

## Security

Modelo: Claude (fallback; o `agy` esgotou 600 s). Rodada 1 reprovada (S1 a S4). Rodada 2, commit 65ef892: S1 a S4 fechados em 1.224 comandos e 122 variantes, nenhum achado provado. O código mudou depois disso, nas correções das rodadas 2 a 5, e o `aifw-security` não reviu essas correções.

## Adversário

Rodadas 1 a 3 com Claude (fallback); 4 e 5 com gemini-4-neon-high. As cinco terminaram com achado provado. Os da rodada 5 (A, B e C) e a ressalva dela foram corrigidos depois, com testes, e o adversário não reviu essa última correção.

Decisão da pessoa em 26/12, depois da rodada 4: uma quinta conferência, sem sexta. O que ficasse mais fraco que a main seria corrigido, as formas raras seriam registradas como limite no ADR-0096, e o trabalho seguiria para o QA.

## QA

Commit 933887e, base ea5c07e (HEAD e `main` comparados lado a lado por um teste pytest meu, fora do projeto, no `tmp_path`).

### Achados provados

**Q1 (média, mais fraco que a `main`): `ForEach`, `Foreach` ou `In` com maiúscula liberam ao revisor apagar ou sobrescrever arquivo do projeto.**

`python/aifw/hook_roles.py`, em `writes_project`: `lead[:1] == ["foreach"] and "in" in item["words"]` compara com diferença de maiúsculas, e o PowerShell não diferencia.

| Comando (agente `aifw-adversary`) | main | HEAD |
| --- | --- | --- |
| `foreach ($f in 'README.md') { Remove-Item $f }` | nega | nega |
| `ForEach ($f in 'README.md') { Remove-Item $f }` | nega | passa |
| `Foreach ($f in 'README.md') { Remove-Item $f }` | nega | passa |
| `foreach ($f In 'README.md') { Remove-Item $f }` | nega | passa |
| `ForEach ($f in 'a.py', 'b.py') { Set-Content $f x }` | nega | passa |
| `ForEach ($file in @('docs/claude-code.md')) { Remove-Item -Force $file }` | nega | passa |

Contradiz `REQ-SUBAGENTS-REVIEWER-GUARD` (destino de escrita legível dentro do projeto é negado) e não está entre os riscos aceitos do ADR-0096. `ForEach` é grafia comum, não forma rara. O núcleo fixo não é afetado (as mesmas formas sobre `.claude/settings.json` são negadas). Correção provável: comparar `foreach` e `in` sem diferenciar maiúsculas, com teste.

**Q2 (baixa): texto em vigor tornado falso e não revisto.**

- `docs/decisions/ADR-0072-fewer-permission-prompts.md:17`, item 4: "A negação de shell que escreve a um revisor orienta usar a ferramenta Write fora do projeto". A mensagem nova em `hook_roles.py` diz "save temporary files outside the project", sem a ferramenta Write, e as definições passam a admitir o Bash. O ADR-0096 não lista o ADR-0072 em "Altera", e o `Status` dele não foi anotado. A entrada não lançada do ADR-0072 no CHANGELOG repete a frase antiga.
- `docs/decisions/ADR-0025-approval-scope.md:32`: "Uma aprovação do AIFW escondida nesse código continua negada". Vale para chamada de função, mas o comando `aifw ... approve` dentro de `os.system` deixou de marcar (o exemplo de `tests_python/test_hooks.py` foi trocado por isso). O comportamento é o aprovado na proposta; falta só o ADR-0096 dizer que altera este ponto.

### Achados da rodada 5, conferidos em HEAD

| Item | Evidência | Situação |
| --- | --- | --- |
| A (`foreach` com hífen) | `'my-dir'` (aspas simples, duplas, sem espaço), `'pre-commit' , 'other.txt'`, `@('test-results')`, `'a-b','c-d'`, `my-dir` sem aspas: todos negados | fechado (a maiúscula é o Q1, outro defeito) |
| B (parênteses na origem) | `cp`, `mv`, `install`, `ln`, `Copy-Item`, `cp -r .../.husky`, `.git`, crases, `$(...)` e variável no destino, 17 formas: HEAD nega todas, a `main` só pergunta | fechado |
| C (`gci <temp>`) | `gci`, `Get-ChildItem` e `dir` sobre pasta temporária passam ao revisor; sobre a pasta atual são negados | fechado |
| Ressalva (`$tmp, 'README.md'`) | negado, nas três ordens testadas | fechado |

O diff da última correção em `writing_text` só acrescenta texto conferido (o segmento além dos destinos), então não afrouxa nada ali.

### Critérios da proposta

| Critério | Evidência | Situação |
| --- | --- | --- |
| Cenários dos três deltas passam como testes; escrita real no núcleo segue negada | `tests_python/test_hook_acts.py`, `test_false_blocks.py`, `test_agent_autonomy.py`, `test_reviewer_guardrails.py`, `test_cascade_new_roles.py`, `test_hooks.py`; suíte: 3210 passaram, nenhuma das 3 falhas é nesses cenários | atendido |
| Recusas gravadas contadas antes e depois | `evidence/replay.md`: somas conferem (11 = 3+4+4; 4 = 2+2; 12 = 4+3+3+1+1; 7 = 6+1). Não reproduzi: os comandos não estão no repositório | atendido, sem reprodução |
| Comparação com a `main` lista tudo o que ficou mais livre, dentro das três regras | `evidence/replay.md`. O Q1 ficou mais livre, não está na lista e é escrita no projeto | não atendido |
| `python -m pytest` e `aifw validate` passam | `evidence/validation.json`: `blocked`. Ver abaixo | não atendido nesta execução |

Cenários: `SCN-HOOK-CONTROL-MENTIONS`, `SCN-HOOK-APPROVAL-MENTIONS`, `SCN-SUBAGENTS-REVIEWER-TEMP` e o Bash de `SCN-HOOK-REVIEWER-TEMP-GUIDE` em `test_hook_acts.py`; o Write em temporário em `test_reviewer_guardrails.py` e a orientação nas definições em `test_fewer_prompts.py`; `SCN-HOOK-APPROVAL-CALLS` em `test_false_blocks.py`; `SCN-AUTONOMY-CHAT-APPROVAL` em `test_agent_autonomy.py`; `SCN-SUBAGENTS-REVIEWER-GUARD` em `test_reviewer_guardrails.py` e `test_cascade_new_roles.py`.

### Suíte e gates

- `aifw validate --change hook-less-strict --write --json`, uma vez: saída 2. Passaram `build`, `cli-docs`, `context-integrity`, `lint`, `manifest`, `project-map`, `secret-scan`, `session-conformance` e `typecheck`. Falharam `tests` e `independent-review` (sem linha de resultado naquele momento).
- O gate guarda só os primeiros 2000 caracteres da saída (`gates.py:188`), então rodei a suíte uma vez para identificar a falha: 3 falhas, 3210 passaram, 9min28 (o limite do gate é 600 s), com outros testes meus rodando em paralelo em parte do tempo.
- As 3 falhas são de tempo: `test_cuts_decisions.py::test_new_project_blocks_a_failed_review[flags1]` (estouro de 30 s), `test_gate_run.py::test_timeout_kills_the_process_tree_within_the_limit` e `test_indirect_code.py::test_scripts_calling_scripts_many_times_stay_fast`. Rodadas sozinhas, passam (4 passaram em 25 s). Atribuo à carga da máquina; o gate `tests` precisa passar depois da correção.

### Textos em vigor

Procurados fora de `changes/`: `escrita real`, `monta uma mensagem`, `UserPromptSubmit`, `FORGES`, `APPROVAL_CODE`, `writing_text`, `o Bash não escreve`, `redirecionamento e heredoc são negados`, `escreve, commita`, `fora do projeto`, `ferramenta Write`, `conta inteiro`, `pipeline inteiro`, `trecho que escreve`, `funções de aprovação`, `ADR-0037/38/54/56/63/72/74` e os cinco ids de requisito, em README, CONSTITUTION, PROJECT_MAP, docs, ADRs, templates, specs atuais, código, testes e CHANGELOG não lançado. Achados: só o Q2. As specs atuais antigas são as que os deltas substituem no arquivamento. Documentação, ADR-0096, CHANGELOG com "Atenção ao atualizar" e `docs/migrations.md` presentes.

### Ressalvas (não reprovam)

- `traceability.yaml` aponta os três artefatos de teste só para `test_hook_acts.py`, que cobre os cenários novos; os demais cenários dos deltas estão nos arquivos citados acima.
- `shell.py`: `[`, `[[` e `test-path` entraram em `READ_ONLY` sem menção em proposta, design, ADR ou CHANGELOG.
- ADR-0037, 0038, 0054 e 0063 não têm no `Status` a nota "pelo ADR-0096", que o projeto costuma pôr.
- Standards (juízo): o laço `foreach` é interpretado em `hook_roles.writes_project`, separado do `for`, tratado em `hook_control.shell_items` (possível Divergent Change); o teste `any(r["kind"] in LOCAL_KINDS and not r.get("unknown") ...)` aparece duas vezes (Duplicated Code). Lint passou.

Resultado: reprovado
