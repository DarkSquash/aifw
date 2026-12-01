# Revisão independente — hook-control-false-positives (rodada 3 de correção)

## Adversário

### Escopo revisado

Revisei o diff desde 8886748: `python/aifw/hooks.py` (`OPENERS`, `BLOCK_CMDLETS`, `TARGETED`, `targets_a_path` e a lógica de `piped` e `feed` em `writing_text`), `tests_python/test_hooks.py`, spec (linha 10), design, ADR-0054, CHANGELOG, `docs/claude-code.md` e a skill (template e cópia). Usei como base os achados de `evidence/independent-review-1.md`, `-2.md` e `-3.md`.

O comparador `r4cmp.py` fica no scratchpad da sessão. Ele roda o `evaluate` de main, 7bf50ff (r1), 8886748 (r2) e da worktree no projeto temporário do `init` dos testes. Rodei com `r2c1.json`, `r2c2.json` (com plano), `r3c1.json`, `r3c2.json` e `r3c3.json`, e com os casos novos de `r4ps.json`, `r4ps2.json`, `r4ps3.json` (PowerShell), `r4sh.json` e `r4sh2.json` (Bash). Resultado de `test_hooks.py` + `test_repo_claude_copies.py`: 89 passed. Código opaco, R6 e a família dele ficaram fora, como combinado.

### Achados anteriores

- A5: fechado. Todos os casos de r2 que deixaram de pedir voltaram a pedir citando o controle, como em main e r1:
  - PowerShell: `Get-ChildItem policies/*.yaml | Remove-Item`, `... | ForEach-Object { ... | Set-Content $_ }`, `ls ... | % { Set-Content $_ x }`, `Rename-Item -NewName { ... }`, `Copy-Item -Destination x/`.
  - Bash: `sudo|env|time|command|nice xargs sed -i`, `parallel sed -i ... {}`, `{ while read ...; }` e `( while read ... )`.
  - Também pedem casos que não estavam no achado: o alias `foreach` (em uma linha com `;` e em várias linhas), `Where-Object`/`?` antes de `Remove-Item`, `Move-Item`, `Clear-Content`, `Set-Content -Value x` sem caminho, `Tee-Object ... | Remove-Item`, `(read f; rm "$f")`, `{ read f; rm "$f"; }`, laços aninhados, `if`/`try` com `}` numa linha própria dentro de `ForEach-Object`, e `case`/`[ ] &&` dentro de `while read`.
  - R7 também fechou: `Get-ChildItem .aifw/impasses|.aifw/runs ... | Remove-Item` voltou a citar o controle do núcleo fixo.
- A1–A4 e R1: não reabriram. Em `r2c1`, `r2c2` (com plano) e `r3c1`, a única diferença entre r2 e a worktree são os casos de A5, que voltaram a pedir. Os falsos positivos que A4 fechou continuam sem pedir:
  - Bash: `git diff -- aifw.yaml | tee [-a] review.diff`, `| sort | tee`, `| sed -n ... > out.txt`, `git show HEAD:aifw.yaml | diff - aifw.yaml > out.txt`, `git log -- aifw.yaml | head | tee out.txt`.
  - PowerShell: `| Out-File out.txt`, `| Out-File -FilePath x -Encoding utf8`, `| Tee-Object [-FilePath] x`, `| Add-Content x`, `| Set-Content review.diff`.
  - Escritas reais com `tee`/`Set-Content`/`Out-File` num controle continuam pedindo: `cat x | tee policies/core.yaml`, `cat x | sudo tee aifw.yaml`, `Get-Content x.yaml | Set-Content aifw.yaml`, `Get-Content x.yaml | Out-File policies/core.yaml`.
- Documentação: a spec (linha 10), o design, o ADR-0054, o CHANGELOG, `docs/claude-code.md` e a skill descrevem a regra nova. A cópia da skill bate com o template; `test_repo_claude_copies.py` passa.

### Achados

Nenhum achado provado.

### Ressalvas (sem reprovar)

- R8. Um bloco de vinculação adiada (*delay-bind scriptblock*) no `-Path` de um cmdlet de `TARGETED` passa pela exceção do caminho explícito (`hooks.py:212-216` e `:269-276`). A guarda de `{` só olha os trechos anteriores do grupo, não as palavras do próprio trecho.
  - Cenário (`python r4cmp.py r4ps.json` e `r4ps2.json`, PowerShell, sem plano). Os dois comandos abaixo reescrevem cada arquivo de `policies/`. Pedem em main e r1, e não pedem nem em r2 nem na worktree:
    - `Get-ChildItem policies/*.yaml | Set-Content -Path { $_.FullName } -Value x`
    - `Get-ChildItem policies/*.yaml | Add-Content -Path { $_.FullName } -Value x`
  - Pela letra da spec, `{ $_.FullName }` não é um "caminho explícito" (linha 10). Mesmo assim, é uma forma rara de escrever: um agente usaria `ForEach-Object { Set-Content -Path $_.FullName ... }`, que pede. Pelo modelo de ameaça combinado, fica como ressalva.
  - Correção de uma linha: incluir `words` do próprio trecho na guarda, ou exigir em `targets_a_path` que o argumento depois de `-Path`/`-FilePath` não comece por `{`.
- Pedidos a mais, aceitos como erro conservador:
  - `git diff -- aifw.yaml | Out-File -Encoding utf8 review.diff` (com o caminho depois de uma opção) pede.
  - Um `ForEach-Object`/`%` com `;` dentro do bloco deixa o `feed` ativo depois do `}`. Por isso `Get-ChildItem policies/*.yaml | % { $n = $_.Name; Write-Host $n }; Set-Content out.txt x` pede, citando `policies/` (`r4ps3.json`).
- R2, R3, R5 e R6 seguem como estavam.

## QA

### Critérios de aceitação (proposal.md) e cenários

| Critério | Evidência |
|---|---|
| SCN-HOOK-CONTROL-FALSE-POSITIVES passa | `tests_python/test_hooks.py::test_control_names_in_reads_and_heredoc_bodies_do_not_ask` (13 casos: heredoc que cita `aifw.yaml`, `git checkout -b x && grep aifw.yaml docs`, `git add <skill> && git commit`, leituras com redirecionamento, `tee`/`Out-File`/`Set-Content` com caminho explícito). Os três exemplos da spec estão nos casos. |
| SCN-HOOK-CONTROL-REAL-WRITES passa | `test_real_writes_to_control_files_still_ask` (24 casos, inclui os cinco da spec: `sed -i`, `cat > .aifw/runs/x <<EOF`, `echo x >> policies/core.yaml`, `rm -rf .aifw/impasses`, `cd docs && cp x ../aifw.yaml`) e `test_powershell_pipes_into_a_writer_ask`. |
| SCN-HOOK-CONTROL-PLANNED passa | `test_control_files_in_the_approved_plan_do_not_ask` (edição de `aifw.yaml` e da skill livre; `.aifw/permissions.yaml` e `.claude/settings.json` pedem; `dirty_control` vazio com `aifw.yaml` alterado e `.aifw/permissions.yaml` ainda apontado), `test_shell_plan_frees_only_the_named_file`, `test_control_words_strip_the_project_path_as_written_and_resolved`, `test_dirty_control_never_frees_the_fixed_core`. |
| Suíte inteira | Rodei `python -m pytest -q -p no:cacheprovider` com `PYTHONPATH=<worktree>/python`: 2956 passed em 114 s. Bate com `evidence/tests.txt` (rodada 3: 2956 passed). A progressão 2921, 2930, 2943, 2956 é coerente com os testes acrescentados em cada rodada. |
| ruff | Rodei `ruff check python tests_python` (All checks passed) e `ruff format --check` (62 files already formatted). Bate com `tests.txt`. |
| Gates | `aifw validate --change hook-control-false-positives`: build passa; o único bloqueio era a falta da linha `Resultado:` deste arquivo (gate `independent-review`), resolvida abaixo. |

Confirmei também, com `evaluate` num projeto do `init`, os não-objetivos da proposta: `git push --force origin main` e `git add aifw.yaml && git commit` continuam pedindo; `echo hi > aifw.yaml` pede citando `aifw.yaml`; `git diff main -- aifw.yaml | tee review.diff` não pede.

### Traceability: incoerente, bloqueia o archive

`.aifw/changes/active/hook-control-false-positives/traceability.yaml` tem `ADR-0054` e `TEST-HOOK-CONTROL` com `status: planned`, mas o ADR-0054 está `Status: aceita` (aprovação em `approval.md`), o `evidence/tests.txt` existe e a suíte passa. Só `DESIGN-HOOK-CONTROL` está `passed`.

Prova: `python -m aifw spec analyze hook-control-false-positives --json` retorna `pass: false`, com `SCENARIO_WITHOUT_VERIFICATION` para os três cenários (`coverage.scenarios`: 3 total, 0 verificados). `spec archive` chama `analyze_change` (`specs.py:554`), então o archive falharia. Compare com `.aifw/changes/archive/2026-11-30-delegation-verdict/traceability.yaml`, que fecha com `passed`.

Ação antes do archive (mecânica, não depende de código): trocar `status` de `ADR-0054` e `TEST-HOOK-CONTROL` para `passed` e rodar `spec analyze` de novo. Não mexi no arquivo, porque o revisor não altera o projeto.

### Documentação contra o comportamento final

- Spec (`specs/claude-hook.delta.yaml`), design, ADR-0054, CHANGELOG, `docs/claude-code.md` e a skill descrevem a mesma regra e o mesmo núcleo fixo (`.git/`, `.husky/`, `change.yaml`, `approval.md`, `.aifw/runs/`, `.aifw/impasses/`, `.claude/settings*`, `evidence/validation.json`) que `HARD_CONTROL` em `hooks.py`. A lista de git sem escrita (`add`, `commit`, `push`, `fetch`) bate com `NON_WRITING_GIT`; `status`, `diff` e `log` são leituras para o `analyze`.
- Template e cópia da skill: diferem só pelo rodapé `aifw-version`/`aifw-sha256`, como manda a memória do projeto; `test_repo_claude_copies.py` passa (rodou na suíte).
- Não há índice de ADR para atualizar (`docs/decisions/README.md` não existe, embora `TASK-ADR` o liste em `paths`; é inofensivo).
- `.aifw/specs/current/claude-hook.yaml` e as projeções não foram tocadas, como o `tasks.yaml` prevê: a spec só muda no `spec sync` do archive. `spec sync` em dry-run roda sem erro.

### Eixo Standards (principle-catalogs/engineering-principles.yaml e smells; nenhum padrão documentado do repositório é violado)

Tudo abaixo é juízo, não violação dura.

- Possível Feature Envy / Divergent Change (`clean-code-cohesion`): `writing_text`, `split_redirects`, `targets_a_path` e as constantes (`REDIRECT_OUT`, `LOOP_START`, `OPENERS`, `BLOCK_CMDLETS`, `TARGETED`, `PATH_PARAMS`) só analisam texto de shell e importam cinco nomes novos de `shell.py` (`git_subcommand`, `program`, `segments`, `split_heredocs`). Moram em `hooks.py`, que cresceu 188 linhas. A proposal previa `shell.py` "se preciso". Mover é refatoração fora do pedido; fica como sugestão.
- Possível função longa (`clean-code-cohesion`): `writing_text` mistura parsing, agrupamento por pipeline e o estado `feed`/`piped` em cerca de 60 linhas. O docstring explica o modelo, o que atenua. Pequenas irregularidades: o `item` é criado como `dict(...)` e depois recebe `item["words"]`, `item["piped"]` e `item["feed"]` por atribuição; `fmt` é um `lambda` com `# noqa: E731`.
- `planned_control(control, paths, target=None, words=())` tem dois modos mutuamente exclusivos (edição e shell) escolhidos por argumento: cheiro leve de parâmetro-bandeira.
- Testes (`clean-code-tests`): `test_control_files_in_the_approved_plan_do_not_ask` monta o plano e o repositório git inline, enquanto o helper `approve()` está definido logo abaixo, e o bloco de `git init/add/commit` aparece duas vezes (Duplicated Code). `test_dirty_control_never_frees_the_fixed_core` não traz o docstring `SCN-...` dos demais. A escolha da ferramenta em `test_control_names_in_reads_and_heredoc_bodies_do_not_ask` usa `command.startswith(...)`, frágil se alguém reordenar os casos.
- Documentação: a mesma frase longa sobre o pipeline aparece em seis lugares (spec, design, ADR, CHANGELOG, docs, skill). Mantê-los em sincronia é custo recorrente, mas cada documento exige o texto e o teste de cópia cobre a skill.

### Ressalvas

- R8 (`Set-Content -Path { $_.FullName }` num pipeline) e R6 (nomes por arquivo temporário): conhecidos e aceitos; não reprovam.
- Efeitos colaterais da minha verificação, todos ignorados pelo git: `.aifw/assessments/` (gravado por `spec analyze`) e `python/aifw_cli.egg-info/` (gerado pelo gate `build`). Não entram no diff.
- Não verifiquei `git restore` e `git reset` isoladamente (só `git checkout --`, citado na spec); a lógica não os exclui de `NON_WRITING_GIT`.

Resultado: aprovado com ressalvas
