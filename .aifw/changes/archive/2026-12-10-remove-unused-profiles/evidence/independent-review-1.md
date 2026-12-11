## Adversário

### Escopo revisado

Eixo Spec sobre `git diff HEAD` (= `evidence/review.diff`), contra `proposal.md` (Scope e Acceptance), `design.md` e `specs/aifw-control-plane.delta.yaml` (REQ-AIFW-REMOVED-PROFILE / SCN-AIFW-REMOVED-PROFILE). Caminhos atacados:

- Leitores de `profiles/<id>`: `policy.resolve_workspace`, `workspace.gate_recipe`, `catalogs.py`, `MANIFEST.in`/`setup.py` (`recursive-include profiles *`, `ASSET_DIRS`), `gates.validate_workspace`, discovery e assessment.
- Manifest antigo com perfil removido: `resolve build/check`, `validate --level L0/L1/L2`, `decision list`, `map check`.
- Flags removidas: `init --flutter` e `init --web` num diretório vazio; `init --python`.
- O que fica fora do escopo e não pode quebrar: `discovery.py` (pubspec/flutter) e `shell.py` (`flutter pub`) não aparecem no diff.
- Grep da Acceptance e artefatos derivados (catalog, PROJECT_MAP, discovery.json, discovered.md, cli-reference, skill `/aifw`).

Verificado (o código da worktree, com `PYTHONPATH=<worktree>/python` e projetos em tmp fora do repositório):

- `init --flutter` e `init --web` saem com 1 (`MANIFEST_INVALID: unrecognized arguments`) e o diretório fica vazio. `init --python` sai com 0 e grava `python-lint` em `.aifw/gates.yaml`. Atende a proposal, Acceptance, item 2.
- Com `profiles: [python, flutter-mobile]` e com `[web-ts]`, `resolve build` e `resolve check` saem com 1 e `POLICY_CONFLICT: Profile '<id>' não existe nesta versão do AIFW...`. O `effective-policy.json` gravado antes fica byte a byte igual. `../python` continua barrado por `slug()`. Atende REQ-AIFW-REMOVED-PROFILE e as duas linhas `then` do SCN.
- `pytest` inteiro: 3018 passed. `ruff check`: limpo. `ruff format --check`: 396 arquivos ok. `aifw map check`: `current: true`. `scripts/generate_cli_reference.py --check`: rc 0.
- O grep da Acceptance, fora do histórico permitido, só acha o nome de arquivo `ADR-0004-flutter-mobile-profile` (em catalog, PROJECT_MAP e discovery.json, porque o arquivo continua como histórico), os testes que usam `web-ts`/`--web` como entrada inválida de propósito e `python/aifw_cli.egg-info/PKG-INFO`, que é gerado e está no `.gitignore` (`*.egg-info/`). O `README.md` é a fonte dele.
- `discovery.py` e `shell.py` não mudaram. A detecção Flutter do adopt e as regras `flutter pub` do hook ficam como estão.

### Achados

**A1. ADR-0057 e design afirmam que um manifest com perfil removido falha em `validate`, e não falha (severidade baixa, documentação da decisão).**

- Onde: `docs/decisions/ADR-0057-remove-unused-profiles.md:29`, na seção Consequências: "falha em `resolve` e `validate` com erro claro até a pessoa tirar o perfil". A mesma afirmação está em `design.md:26` ("passa a falhar em `resolve`/`validate`").
- Cenário: projeto inicializado e com `aifw resolve build` feito; depois `spec.profiles` passa a `[flutter-mobile]`.
- Resultado: `aifw validate --level L0 --json` sai com 0 (`status: pass`, gate `manifest` "Manifest cproj is valid and pinned."). Em L1 e L2 o bloqueio vem só de gate `tests` sem comando, e a saída não cita `flutter-mobile` nem `POLICY_CONFLICT`. `aifw decision list` também sai com 0. O motivo: `policy.resolve_workspace` só é chamado por `cli.py:526` (ação `resolve`), e `gates.validate_workspace` nunca lê os perfis.
- Evidência: `C:\Users\DarkSquash\AppData\Local\Temp\claude\s\340564071192\scratchpad\test_adv_probe2.py`, rodado com `AIFW_W=<worktree> python -m pytest -s`. A saída foi `L0 0 False False {"status": "pass", ...}`.
- Impacto: o ADR, que é o registro da decisão, descreve uma salvaguarda que não existe. Quem tiver um manifest antigo continua validando com o `effective-policy.json` antigo, que ainda tem as regras do perfil removido, e o único sinal aparece quando roda `resolve`. A spec (REQ-AIFW-REMOVED-PROFILE) só exige a falha na resolução, e isso o código cumpre. Então o defeito está no texto, não no código.
- Correção mínima: no ADR-0057 e no design, trocar "`resolve` e `validate`" por "`resolve`". A alternativa é fazer o gate `manifest` checar se cada perfil existe, mas isso já vai além da spec.

### Ressalvas (sem prova de defeito; não reprovam)

- R1. `catalogs.py:31-32` com um perfil removido faz `glob` numa pasta que não existe e devolve vazio sem avisar: `decision list` sai com 0 e omite o catálogo `state-management`. A proposal põe `catalogs.py` nos Non-goals (o corte fica para o PRA-7), então isso fica registrado e não reprova.
- R2. `HOW_TO_USE.md`, seção "Primeiro uso em um projeto Flutter existente", ainda diz que o agente "usa os catálogos de decisão para recomendar padrões" como Riverpod e Bloc. O único catálogo de gerência de estado era `profiles/flutter-mobile/decisions/state-management.yaml`, que foi apagado, e `decision-catalogs/` não tem nenhum. O texto não cita o perfil, então passa no grep da Acceptance, mas a promessa ficou mais fraca do que parece.
- R3. Empacotamento: `setup.py` copia `profiles/` para `build/lib/aifw/data` com `copytree(dirs_exist_ok=True)`, que não apaga nada. Um `build/` velho dentro da árvore levaria `profiles/flutter-mobile` para o wheel, e aí `resolve` aceitaria o perfil. A worktree não tem `build/` e o CI usa checkout limpo, então isso não acontece aqui. O comportamento já existia antes desta mudança.
- R4. `docs/decisions/ADR-0018-audit-closure.md:15` ainda cita a receita "Flutter com detecção de FVM". É ADR antigo, que a Acceptance põe como histórico.
- R5. O `/aifw` instalado no home vai aparecer como desatualizado no `doctor` até rodar `aifw claude install`. Esse é o efeito esperado de mudar o template.
- R6. A mensagem do erro diz "não existe nesta versão do AIFW", e a proposal §3 sugeria "não existe mais nesta versão". A diferença é só de redação: a Acceptance pede apenas que o perfil seja nomeado.

Resultado: reprovado
