# Revisão independente: Hook com menos bloqueios por engano

As rodadas anteriores estão em `evidence/independent-review-1.md` a `independent-review-5.md`, e as duas primeiras do QA em `independent-review-6-qa.md` e `independent-review-7-qa.md`.

## Security

Modelo: Claude (fallback; o `agy` esgotou 600 s). Rodada 1 reprovada (S1 a S4). Rodada 2, commit 65ef892: S1 a S4 fechados em 1.224 comandos e 122 variantes, nenhum achado provado. O código mudou depois disso, nas correções das rodadas 2 a 5 e da primeira rodada do QA, e o `aifw-security` não reviu essas correções.

## Adversário

Rodadas 1 a 3 com Claude (fallback); 4 e 5 com gemini-4-neon-high. As cinco terminaram com achado provado. Os da rodada 5 (A, B e C) e a ressalva dela foram corrigidos depois, com testes, e o adversário não reviu essa última correção.

Decisão da pessoa em 26/12, depois da rodada 4: uma quinta conferência, sem sexta. O que ficasse mais fraco que a main seria corrigido, as formas raras seriam registradas como limite no ADR-0096, e o trabalho seguiria para o QA.

## QA

Rodada 3, commit c74ea12. O código é o mesmo da rodada 2 (3609d57): desde então mudaram só o CHANGELOG e os arquivos de registro da mudança (`git diff 3609d57`). Nenhum achado em aberto.

**Veredito: aprovado com ressalvas. O gate `tests` falhou em duas execuções do `aifw validate` neste código, por um teste de tempo, e o mesmo comando do gate, rodado sozinho depois, passou inteiro (3219 testes).**

O veredito é da revisão e não substitui o gate: a mudança só segue para arquivamento e PR se o `validate` final, rodado pela sessão principal com este arquivo pronto, sair com 0.

- Q1 (maiúsculas em `foreach` e `in`) e Q2 (ADR-0025 e ADR-0072): fechados na rodada 2, com a evidência em `evidence/independent-review-7-qa.md`.
- Achados A, B e C da rodada 5 do adversário e a ressalva dela: fechados, conferidos lado a lado com a `main` na rodada 1 (`evidence/independent-review-6-qa.md`, com a correção anotada no topo).
- A entrada do CHANGELOG agora cita os seis ADRs alterados, os mesmos do campo "Altera" do ADR-0096.

### Critérios da proposta

| Critério | Evidência |
| --- | --- |
| Cenários dos três deltas passam como testes; escrita real no núcleo segue negada | `tests_python/test_hook_acts.py`, `test_false_blocks.py`, `test_agent_autonomy.py`, `test_reviewer_guardrails.py`, `test_cascade_new_roles.py`, `test_hooks.py`, `test_fewer_prompts.py`: a suíte inteira passou |
| Recusas gravadas contadas antes e depois | `evidence/replay.md`: as somas conferem. Não reproduzi, porque os comandos não estão no repositório |
| Comparação com a `main` lista o que ficou mais livre, dentro das três regras | `evidence/replay.md`; o caso que faltava era o Q1, fechado |
| `python -m pytest` e `aifw validate` passam | `pytest` passou (3219). O `validate` com saída 0 ainda falta: é a execução final da sessão principal |

### Suíte e gates

- `aifw validate` neste código: duas execuções, nas rodadas 2 e 3 do QA, ambas com saída 2 pelo gate `tests`. Os demais gates passaram (na rodada 2 e na 3, o `independent-review` também).
- O gate corta a saída em 2000 caracteres e não nomeia a falha. O teste é `tests_python/test_indirect_code.py::test_scripts_calling_scripts_many_times_stay_fast`, identificado fora do gate: na rodada 2, a suíte rodada em seguida falhou só nele, por tempo (3,1 s para um limite de 3 s); na rodada 3, por dedução do `.pytest_cache`, que já o listava e não foi regravado pelo gate.
- Depois da segunda falha, rodei o mesmo comando do gate (`python -m pytest -q -n auto`), sozinho, no mesmo código: 3219 passaram, nenhuma falha, 6min28.
- O teste passa sozinho (1,5 s), e a mudança não toca o caminho que ele mede. A sessão principal informa que outra sessão carregava a CPU em um dos gates e que mediu o cenário em tempo de CPU, com 6 sementes de hash: `main` 1,28 a 1,66 s, HEAD 1,36 a 1,61 s. Não repeti essa medição.

### Textos em vigor

Termos procurados na rodada 1, fora de `changes/`: `escrita real`, `monta uma mensagem`, `UserPromptSubmit`, `FORGES`, `APPROVAL_CODE`, `writing_text`, `o Bash não escreve`, `redirecionamento e heredoc são negados`, `escreve, commita`, `fora do projeto`, `ferramenta Write`, `conta inteiro`, `pipeline inteiro`, `trecho que escreve`, `funções de aprovação`, os ADRs alterados e os cinco ids de requisito, em README, CONSTITUTION, PROJECT_MAP, docs, templates, specs atuais, código, testes e CHANGELOG não lançado. O único achado foi o Q2, fechado. As specs atuais antigas são as que os deltas substituem no arquivamento.

### Ressalvas (não reprovam)

- `test_scripts_calling_scripts_many_times_stay_fast` mede tempo de relógio com limite de 3 s e é instável sob `-n auto`: pode voltar a falhar no `validate` final ou na CI. Se repetir, a correção é no teste (folgar o limite ou medir CPU), em separado.
- Pela leitura do código, sem teste: com `exit` sem diferenciar maiúsculas em `hook_control.py`, `cd <temp> || Exit 1; touch a` passa ao revisor também no bash, onde `Exit` não existe. É forma que ninguém escreve por engano.
- `traceability.yaml` aponta os três artefatos de teste só para `test_hook_acts.py`, que cobre os cenários novos.
- `shell.py`: `[`, `[[` e `test-path` entraram em `READ_ONLY` sem menção em proposta, ADR ou CHANGELOG.
- ADR-0025, 0037, 0038, 0054, 0063 e 0072 não têm no `Status` a nota "pelo ADR-0096", que o projeto costuma pôr.
- Standards (juízo): o `foreach` é interpretado em `hook_roles` e o `for` em `hook_control`; um teste de `LOCAL_KINDS` aparece duas vezes.

Resultado: aprovado com ressalvas
