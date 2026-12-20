# Revisão independente — audit-cuts-decisions

Revisão em etapas (ADR-0038, ADR-0069, ADR-0073) do diff `3bfd952..915c351`. As rodadas 1 e 2, reprovadas pelo `aifw-adversary`, estão em `evidence/independent-review-1.md` e `evidence/independent-review-2.md`. O Neon estava indisponível (`agy` devolveu `no output produced`), e os revisores rodaram no modelo de reserva. `aifw-security` e `aifw-adversary` devolveram a seção na resposta e o orquestrador transcreveu.

Histórico das rodadas:

1. Rodada 1 (`3bfd952..44aa11c`): security sem achado; adversário reprovou porque o piso do diff no hook de pedidos ficava menor que na `main` quando a árvore desfazia um commit da branch. Corrigido em `e764835`: o piso soma o diff contra o branch padrão ao diff contra `HEAD`.
2. Rodada 2 (`44aa11c..e764835`): adversário reprovou porque a lista de bases chegava inteira ao `git diff` de `added_text` e derrubava o avaliador com arquivo de código no diff. Corrigido em `915c351`: `routing.diff_refs` normaliza as bases para `changed_files` e `added_text`.
3. Rodada 3 (`56af705..915c351`): adversário sem achado.

## Security

Modelo: Claude (fallback); conversation_id: n/a. Revisou o diff da rodada 1 (`3bfd952..44aa11c`); as correções das rodadas seguintes foram revistas só pelo adversário, que foi quem reprovou.

Escopo: `shell.py`, `hooks.py`, `routing.py`, `assessment.py`, `cli.py`, `context.py`, `impasse.py`, `intake.py`, `brownfield.py`, `gates.py`, `workspace.py`, schemas, scaffolds e `.aifw/permissions.yaml`, contra o modelo de ameaça aceito (ADR-0034, ADR-0037). O corte da prova por commit assinado é decisão aprovada e não entrou como achado.

### Achados

Nenhum achado provado.

### Conferido com cenário rodado

1. Proteções fora do plano: nenhuma foi aberta. `git commit -S` e variantes continuam `commit`; `git tag -s` continua `git-local`; push assinado continua pedindo confirmação. Núcleo fixo, aprovações humanas no shell do agente, leitura de `.env`, push e instalação: sem mudança. Com impasse OPEN, `Edit` e `rm -rf` são negados.
2. `context.py`: `depends-on` e `sources` continuam passando por `safe_path`, e os links por `inside`. Nenhuma dependência é lida. A saída não traz corpo de documento.
3. Envio para fora: o único envio com conteúdo do projeto é `decide()`, que aplica `redact`. Os ramos de Charter, specs e tentativas de impasse saíram. Projeto `confidential` ou `restricted` continua recusado.
4. `default_base`: só passa argumentos fixos ao git; o que segue para o `git diff` é o hash devolvido pelo `merge-base`.
5. Revisão `hard` e limite do impasse: só endureceram.

### Ressalvas (sem prova de exploração)

- `default_base` faz até quatro chamadas git por pedido sem `timeout`. É o mesmo padrão do `git diff` que já rodava ali.
- `git tag -s` e `git -c core.sshCommand=... commit -S` deixaram de pedir confirmação. Vem do corte aprovado.
- A ressalva do piso que podia cair virou o achado 1 do adversário na rodada 1 e foi corrigida.

Não verificado: a `main` lado a lado (comparada pelo diff), a suíte inteira e o teste de symlink no Windows.

## Adversário

Modelo: Claude (fallback); conversation_id: n/a. Rodada 3: o diff `56af705..915c351` (`routing.diff_refs`, `changed_files`, `assessment.added_text` e os testes novos) contra o achado da rodada 2.

### Achados

Nenhum provado.

### Verificação

1. O teste da rodada 2 passa (3 de 3). Pelo hook de pedidos, nenhum destes casos dá "indisponível", e em todos sai a classificação: arquivo de código editado na árvore, na branch e na `main`; commit na branch com a árvore limpa; arquivo novo não rastreado; repositório sem commits; HEAD destacado.
2. Ninguém mais recebe a lista de bases sem tratá-la: no caminho `user_prompt`, `assess`, a lista só vai para `changed_files` e `added_text`, e os dois passam por `diff_refs`. O registro de `assess` não guarda a base.
3. `added_text` com duas refs: o mesmo arquivo nos dois diffs não quebra a montagem; entram as linhas adicionadas no commit da branch e as da árvore. Os gatilhos não ficam menores que com `HEAD`. Ref inválida, `[None, None]` e repositório sem commits não levantam erro.
4. `change classify --diff` e `change assess --diff`, com e sem `--base`, não mudaram.

Conferido sem achado na rodada 1: A1, A2 (inclusive projeto antigo com os dois arquivos do resolvedor e `spec.profiles` desconhecido), A3 (inclusive `mode: on` sem aspas, valor inválido e logs antigos), A4, A5, A6 e A7.

### Ressalvas

1. Quando um arquivo aparece nos dois diffs, as linhas adicionadas dele entram duas vezes no texto dos gatilhos; só alimenta busca por expressão regular.
2. Sem `origin/HEAD` e com um `main` local antigo, o piso sobe a mais, que é a direção permitida.
3. `docs/migrations.md` ainda cita `aifw resolve build` e `context index --write` nas notas antigas; a nota nova avisa.
4. `enabled(root, "intake")` devolve verdadeiro com o nome antigo na lista; nenhum código chama com outro recurso.
5. `policies/core.yaml` e a Constituição continuam citando effective policy; está nos Non-goals e no ADR-0076.

Não verificado: o build do wheel, a suíte completa e o Linux.

## QA

Perfil de revisão: completo. Eixos Standards, critérios, evidências, testes, gates e documentação, contra `HEAD` (`3bfd952..HEAD`, sem o arquivo de revisão).

### Comandos rodados

| Comando | Resultado |
| --- | --- |
| `.venv/Scripts/python.exe -m pytest tests_python -q -p no:cacheprovider` | 1819 passaram em 273 s (igual a `evidence/tests.txt`) |
| `ruff check .` / `ruff format --check .` | limpos / 219 arquivos já formatados |
| `aifw spec validate audit-cuts-decisions` | `pass: true`, sem achados |
| `aifw spec analyze audit-cuts-decisions` | `pass: true`, sem achados |
| `aifw spec sync audit-cuts-decisions --dry-run` | roda; mostra as mudanças das 4 capabilities |
| `aifw context check --json` | `status: pass`, sem achados |
| `aifw map check --json` | `current: true` |
| `aifw secrets scan` | `pass`, sem achados |
| `aifw validate --change audit-cuts-decisions --json` | passam: build, context-integrity, lint, manifest, project-map, secret-scan, session-conformance, tests, typecheck. Bloqueiam: `independent-review` (a linha `Resultado:` ainda não existia na hora da execução) e `cli-docs` (ver ressalva 1, falso positivo do ambiente) |
| `scripts/generate_cli_reference.py --check` | o hook negou rodar o script; comparei a saída de `render()` do `.venv` (Python 3.14.7) com `docs/cli-reference.generated.md` num script fora do projeto: nenhuma diferença, sem CRLF |

### Critérios

- A1: `tests_python/test_cuts_signing.py` (Charter sem assinatura com `requireSignedCommit: true`, adoção e decisão de impasse sem assinatura, `git commit -S` como commit comum, `signing.py` ausente e nenhum módulo o cita). Passa. `.aifw/permissions.yaml` sem a chave.
- A2: `test_cuts_resolver.py` (`resolve build/check` dão erro de uso, `init` com e sem `--python` não cria os dois arquivos, projeto antigo roda `doctor` e `validate`, `policy.py` e os dois schemas ausentes). Passa.
- A3: `test_cuts_assessor.py` (só `tasks`; os três comandos não chamam o serviço; `report --feature intake` recusado; sem `criteria`/`criteriaMet`, `criticalDemoted` fica; `on`, `shadow` ligam e `off` não; manifesto com nomes antigos válido; este repositório com `mode: "on"` e `features: [tasks]`). Passa.
- A4: `test_cuts_context.py` (`--write` desconhecido, edição sem achado, `required: "sim"` sem achado, `context-index.json` antigo sem efeito, referência quebrada e restrita continuam achados, `.env` não lido). Passa.
- A5: `test_dead_weight_is_gone` e `test_doctor_never_starts_wsl` (nenhum `wsl` no comando, sem a chave `wsl`). `evals/`, `change-case.schema.json` e `change-case.yaml` fora do repositório; `git grep` não acha citação fora de ADR, CHANGELOG e mudanças. Passa.
- A6: `test_new_project_blocks_a_failed_review` e `..._archives_an_approved_review`, com e sem `--python`. Conferi `templates/project-scaffold.json` e `profiles/python/gates.yaml`: `hard`. Conferi também a afirmação do CHANGELOG sobre `validate --level L2` sem `--change`: num projeto novo com uma mudança L2 ativa, o gate sai `not-run`, `hard`, com o `--change` apontado. Passa.
- A7: `test_a_committed_constitution_change_keeps_the_floor_at_l3` (`main` e `master`), `test_without_a_default_branch...`, `test_a_repository_without_commits...`, `test_the_prompt_floor_never_drops_below...` e os da rodada 2. Passa.
- A8: `test_every_unsuccessful_attempt_counts_toward_the_limit` (L2 com 2 inconclusivas, L0 com 5, mistos) e `test_four_attempts_in_l0_stay_suspected`. Passa.
- A9: suíte, `ruff`, `context check`, `map check`, `secrets scan` e referência da CLI conferidos acima. `aifw.yaml` e `.aifw/permissions.yaml` sem as chaves cortadas.

### Rastreabilidade

- Todos os 11 cenários dos deltas têm teste que os exerce de verdade, não só o vínculo: NO-SIGNED-COMMIT, NO-RESOLVER, TASKS-ONLY, FAIL-FAST (`test_a_401_is_asked_once...`), CONTEXT-INTEGRITY, DIFF-BASE, IMPASSE-LIMIT, DOCTOR-LOCAL, REVIEW-HARD-DEFAULT, e os dois herdados (`test_agent_autonomy.py`, `test_context_links.py`).
- Os 9 artefatos de `traceability.yaml` existem (7 testes, ADR-0076, `design.md`); as 6 tarefas estão `done`.
- Ressalva 5: `MANIFEST.in` e `setup.py` foram editados e não estão nos `paths` de nenhuma tarefa. Com `changeScope: allow` é só contrato incompleto.

### Standards

- `ruff` limpo; nenhum nome de módulo, função ou constante de `assessment.py`, `context.py` e `routing.py` ficou sem uso (varredura de ocorrências por nome em `python/`, `tests_python/` e `scripts/`). Imports de `signing`, `policy`, `case_file`, `fingerprint`, `check_context` saíram junto.
- `git grep` por `signing`, `effective-policy`, `framework.lock`, `context-index`, `DOCUMENT_CHANGED`, `weakAnswers`, `weakTraces`, `criteriaMet`, `compare_attempt`, `review_intake`, `review_traces`, `pending_notices`, `wsl` e `evals/` fora de ADR, CHANGELOG e mudanças: só sobram as menções intencionais (nota de migração, "aceita e ignorada" no schema e nas docs, `policies/core.yaml` e `.aifw/specs/current/`, que o archive sincroniza).
- Mensagens de ajuda da CLI (`change assess`, `assess report/verdict`, `context index/check`, `doctor`) já descrevem o comportamento novo; a referência gerada confere com o parser.
- Smells (juízo, não violação): `--feature` com uma só escolha (`tasks`) e `LOGS`/`VALUES` com um só item no `assessment.py` são Speculative Generality leve, mas mantidos de propósito por compatibilidade da CLI; `diff_refs` e `default_base` em `routing.py` não duplicam código.
- Ressalva 6: o docstring de `python/aifw/context.py` ainda diz "dependency selection" (sobra do ADR-0065, não do corte).

### Documentação contra o código

- ADR-0076, a entrada do CHANGELOG, `README.md`, `HOW_TO_USE.md`, `docs/*.md` tocados e a skill `aifw-workflow`: nenhum comando, opção ou comportamento descrito que não exista. `aifw resolve build/check` e `context index --write` só aparecem nas notas históricas de `docs/migrations.md` (a nota nova explica) e nas listas de "o que saiu".
- A seção "Atenção ao atualizar" do CHANGELOG cobre: os comandos e opções que saem, `assess verdict --value` só com caminhos, `doctor` sem `wsl` e `guidance`, `hard` em projeto novo com `validate --level` sem `--change`, limite do impasse, piso do diff, `requireSignedCommit` e nomes de recurso ignorados, `weakAnswers`/`weakTraces`, arquivos antigos sem leitor. Completa.
- Ressalva 7: `mode: "on"` no `aifw.yaml` deste repositório e dos que adotarem o nome novo só valida com um `aifw` instalado já com esta versão; o CHANGELOG não diz isso (diferente da nota de `spec.multica`). `shadow` continua valendo.
- Ressalva 8: `README.md` ficou com "inventário de documentação, checagem de referências;" (vírgula sobrando, trivial).

### `scripts/verify_wheel.py`

Li o script contra o código atual e rodei os passos que ele roda, com o `aifw` do `.venv`, numa pasta fora do projeto: `--version` dá 0.5.0, `init --python --json` ok, `map check --json` ok (0), `intake status --json` sai 2 como o script espera, `context index --json` e `context check --json` saem 0 com `docs/login.md` sem front matter, e `schemas/project-manifest.schema.json` existe. Nenhum passo falha. `setup.py` e `MANIFEST.in` sem `evals`. Não rodei o script de ponta a ponta nem construí o wheel.

### Risco de Linux

Li `tests_python/test_cuts_*.py`. Nada depende de separador de caminho, fim de linha ou do `init.defaultBranch`: os repositórios usam `git init -b <nome>` (o teste de assinatura usa `git init -q` e não depende do nome), as identidades vêm de `-c user.name/user.email/commit.gpgsign` e o `conftest` zera `gpgsign`. O erro de uso do `resolve` é o `invalid choice: 'resolve'` do argparse, igual no 3.11. Em `l2_change`, o `validate --change` roda de verdade os gates do projeto novo (`python -m pytest`, `aifw ...`); no Linux eles podem falhar por outro motivo, mas o teste só exige `independent-review` entre os bloqueios e a parte do `archive` usa `run=passing`. Não rodei no Linux nem no 3.11 (a máquina tem 3.14).

### Ressalvas

1. `cli-docs` bloqueou o `validate --change` aqui, mas é do ambiente: o gate roda `python` do PATH, que importa o `aifw` do checkout principal (instalação editável), não do worktree. Com o Python do `.venv` a saída gerada é idêntica ao arquivo versionado. Na CI não se aplica.
2. `independent-review` bloqueou só porque a linha `Resultado:` não existia ainda; com ela, o gate lê o veredito.
3. `policies/core.yaml` ainda lista `evidence: [effective-policy]`; está nos Non-goals e no ADR.
4. As ressalvas 5 a 8 acima, sem prova de falha.

Não verificado: Linux, Python 3.11, o wheel construído e instalado, e a regeneração real da referência da CLI pelo script (só a comparação equivalente).

Resultado: aprovado com ressalvas
