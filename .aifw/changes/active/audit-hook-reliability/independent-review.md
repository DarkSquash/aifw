# Revisão independente — audit-hook-reliability

Mudança L3 CRITICAL. Diff final: `c2eebf0..da91fe4`. As rodadas reprovadas estão em `evidence/independent-review-1.md`, `evidence/independent-review-2.md` e `evidence/independent-review-3.md`. As seções Security e Adversário foram devolvidas na resposta dos revisores e transcritas aqui pela sessão orquestradora. O Neon ficou indisponível (`agy` devolveu "no output produced" duas vezes para cada revisor na rodada 1), então os dois revisaram no fallback com `model: opus`.

Histórico:

- Rodada 1 (`c2eebf0..105f0ac`): Security e Adversário reprovaram. "Sim, aprovar" seguido de condição gravava aprovação; `change.yaml`/`approval.md` fora de `.aifw/changes/` continuavam negados no shell. Corrigido em `46d5e63`.
- Rodada 2 (`105f0ac..46d5e63`): Adversário sem achado provado; Security reprovou: comando recursivo com o nome solto (`find . -name change.yaml -exec ...`) deixou de ser negado. Corrigido em `e99eec4`.
- Rodada 3 (`46d5e63..e99eec4`): só o Security, sem achado provado.
- QA, primeira passada (`c2eebf0..e99eec4`): reprovou por dois gates do `aifw validate`: `secret-scan` (literal com formato de chave em `tests_python/test_git_helper.py:30`) e `context-integrity` (referência quebrada em `docs/claude-code.md:88`). Critérios A1 a A14 cobertos. Corrigido em `da91fe4`. Foi a terceira reprovação: a revisão parou e a pessoa autorizou no chat da thread ("sim", 2026-12-19) mais uma passada do QA.
- QA, segunda passada (`e99eec4..da91fe4`): seção `## QA` abaixo.

Cenários que o `aifw spec analyze` marcou como rastro fraco (`assessment.weakTraces`, aviso, não bloqueio): REQ-ROLES-TOP-MODEL / SCN-ROLES-TOP-MODEL (0.218), REQ-HOOK-LOG-INTEGRITY / SCN-HOOK-LOG-BAD-LINE (0.481), REQ-HOOK-STOP-BASELINE / SCN-HOOK-STOP-COMPACT (0.386). Os testes que os cobrem são `tests_python/test_false_blocks.py` e `test_cascade.py` (modelo do topo), `tests_python/test_jsonl.py` (linha ruim) e `tests_python/test_stop_baseline.py` (compactação).

## Security

Modelo: Claude (fallback); conversation_id: n/a

Rodada 3. Escopo: o diff `46d5e63..e99eec4`: `python/aifw/hooks.py` (`control_target`, ramo de shell), `tests_python/test_false_blocks.py`, REQ-HOOK-CONTROL-NAMES em `specs/claude-hook.delta.yaml`, `CHANGELOG.md` e `docs/claude-code.md`, mais o achado 1 da rodada 2.

O achado 1 da rodada 2 está corrigido. Em `python/aifw/hooks.py:373-375`, quando o comando não chega a `.aifw`, o código ainda procura `change.yaml` e `approval.md` com `(?<![\w.-])(?<!\w/)`:

- o nome casa depois de espaço, `=`, aspas ou `./` (`-name change.yaml`, `--include=change.yaml`, `> approval.md`, `./approval.md`);
- o nome não casa depois de uma pasta comum (`docs/approval.md`) nem dentro de outra palavra (`exchange.yaml`).

`tests_python/test_false_blocks.py` passou inteira (63 testes), incluindo `test_writes_to_the_fixed_core_stay_denied`, que exige `deny` com o motivo "núcleo fixo" para `find . -name change.yaml -exec sed -i s/a/b/ {} +`, `grep -rl status --include=change.yaml . | xargs sed -i s/a/b/`, `find . -name approval.md -exec rm {} +`, `echo x > approval.md` e `echo x > ./approval.md`.

O diff não abriu outra brecha: o trecho novo só acrescenta itens a `matches`, então pode negar mais, nunca liberar mais. O ramo das ferramentas de edição ficou igual. Spec, CHANGELOG e `docs/claude-code.md` descrevem o mesmo comportamento do código.

Ressalvas:

1. A regex nova não exige limite no fim do nome: `> approval.md.bak` ou `> change.yaml.orig` na raiz também são negados. Falso bloqueio, não brecha.

A prova vem da suíte e da leitura do código; não houve sonda direta no hook. Variantes por grafia ou curinga ficaram fora do escopo (ADR-0034, ADR-0037). Sem achado provado.

## Adversário

Modelo: Claude (fallback); conversation_id: n/a

Rodada 2 (o adversário não reprovou nela, então não voltou na rodada 3). Escopo: o diff `105f0ac..46d5e63`: `specs.py` (`CARD_LABEL`, `HOLDING`, `approving`), `hooks.py` (`control_target`, ramo do shell), os dois deltas de spec, CHANGELOG, `docs/claude-code.md`, ADR-0074, comentário em `claude.py` e os testes `test_chat_approval.py` e `test_false_blocks.py` (100 passed). Sonda Python sobre a HEAD num projeto temporário.

- Achado 1 da rodada 1 (rótulo do card com condição): corrigido. Não aprovam "Sim, aprovar, mas", "Sim, aprovar, porem espera", "Sim, aprovar, NÃO", "sim, aprovar nao", "Sim, aprovar, cancelado", "Sim, aprovar?" e "Sim, aprovarei depois"; os cinco casos de `LABEL_HOLDS` derrubam o pedido pelo fluxo `say()`. Continuam aprovando "Sim, aprovar", "sim aprovar", "SIM, APROVAR", "Sim, aprovar!" e "Sim, aprovar a mudança big como está". Sem regressão contra a main (`c2eebf0`) no rótulo.
- Achado 2 da rodada 1 (nomes soltos no shell): corrigido. Passam `echo x > docs/approval.md`, `cp a.md docs/approval.md` e `sed -i s/a/b/ src/billing/change.yaml`. Continuam negados a escrita com cwd na pasta da mudança, `../approval.md` a partir de `evidence`, `Set-Location ...; Set-Content approval.md x`, `.AIFW/.../APPROVAL.md`, `appr*.md` na pasta da mudança e `*/*/*/*/approval.md` a partir da raiz. O resto do núcleo fixo não mudou; SCN-HOOK-CONTROL-NAMES e A11 passam.

Ressalvas (sem prova contra a spec):

- R5. Rótulo seguido de pedido extra sem palavra de espera ainda aprova ("Sim, aprovar e reescreve o auth", "Sim, aprovar, aguarde"); a main fazia o mesmo.
- R6. `cd "$DIR" && echo x > approval.md` não chega a `.aifw/` no texto. Na rodada 2 deixava de ser negado; depois de `e99eec4` o nome sem pasta volta a contar.

Não verificado: o fluxo real do card em thread do Claude Projects e a suíte em Linux. Sem achado provado.

## QA

Perfil de revisão: completo (adversário e security já rodaram). Segunda passada. Escopo: spec, critérios A1 a A15 e o modelo de ameaça aceito (ADR-0034, ADR-0037). Diff `e99eec4..da91fe4` (código: só `tests_python/test_git_helper.py`; o resto é `CHANGELOG.md`, `docs/claude-code.md` e evidência). Nenhum arquivo de `python/` mudou, então a cobertura de A1 a A14 da passada anterior (`evidence/independent-review-3.md`, seção `## QA`) continua valendo.

Os dois bloqueios da primeira passada:

1. `secret-scan`: corrigido. `tests_python/test_git_helper.py:30` agora monta o valor por concatenação (`"AKIA" + "ABCDEFGHIJKLMNOP"`), no mesmo padrão de `SAMPLES` em `test_verdict_keep.py`. O teste continua exercitando o mesmo conteúdo em tempo de execução (A14). Gate `secret-scan`: pass.
2. `context-integrity`: corrigido. `CHANGELOG.md` e `docs/claude-code.md:88` trocaram `docs/approval.md` por "um `approval.md` numa pasta de documentação"; `grep` por `docs/approval.md` em `docs`, `CHANGELOG.md` e `.aifw/adr` não acha mais nada. O texto descreve o mesmo comportamento (nome com pasta fora de `.aifw` não conta no shell; nome sem pasta conta, ADR-0074), sem mudar o sentido. Gate `context-integrity`: pass.

`aifw validate --change audit-hook-reliability` (executável do worktree, `.venv/Scripts/aifw.exe`, sem `--write`, uma vez, em segundo plano). Resultado: `blocked`, com um único bloqueio: `independent-review` ("needs a line `Resultado: ...`"), esperado nesta execução porque a linha ainda não existia, não é achado. Passaram: `build`, `cli-docs`, `context-integrity`, `human-approval` ("Approved by human:DarkSquash"), `lint`, `manifest`, `project-map`, `secret-scan`, `session-conformance`, `tests` (o gate rodou a suíte; não a rodei avulsa), `typecheck`. `missingArtifacts` vazio.

Evidência de testes: `evidence/tests.txt` registra 1689 passed, `ruff check` e `ruff format --check` limpos sobre `da91fe4` (rodados pela sessão orquestradora); o gate `tests` repassou nesta execução.

Critérios:

- A1 a A14: cobertos como na passada anterior (`test_hook_output.py`, `test_jsonl.py`, `test_stop_baseline.py`, `test_chat_approval.py`, `test_review_verdict.py`, `test_verdict_keep.py`, `test_false_blocks.py`, `test_cascade.py`, `test_git_helper.py` etc.). O diff desta passada não toca o código desses critérios. Ressalvas herdadas, sem prova contra a spec: A12 não tem teste de "push para a branch padrão" via `Monitor` (mesmo caminho do Bash); R5 e R6 do adversário e a ressalva 1 do Security.
- A15 (suíte e gates): atendido no Windows. Suíte e `ruff` verdes; todos os gates passam, exceto `independent-review`, que só falta a linha `Resultado:` deste arquivo.

Documentação e derivados: ADR-0074 e as notas nas ADR-0037, 0046, 0048 e 0053, CHANGELOG, `docs/claude-code.md`, `docs/routing.md`, skill e templates já atualizados; esta passada manteve CHANGELOG e `docs/claude-code.md` consistentes entre si.

Eixo Standards: sem violação de padrão documentado. O literal montado segue a convenção do repositório de não guardar amostras com formato de segredo. Smell (juízo, sem peso): `hooks.py` cresceu em linhas ao longo da mudança; a divisão está fora do escopo.

Não verificado: Linux (roda só no CI do PR), PowerShell com `bash` do WSL (2 casos de `test_cascade_new_roles.py` já falhavam antes da mudança), fluxo real do card no Claude Projects.

Resultado: aprovado com ressalvas
