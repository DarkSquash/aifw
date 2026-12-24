# Revisão independente

## Security

Rodada 1, sem achado provado (modelo gemini-4-neon-high; conversation_id: 9c184f5e-5568-453a-bdfa-68df52c0e9e2). Seção completa em `evidence/independent-review-1.md`.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: c2c47699-9c0b-4b15-b770-25491500a258

Escopo: rodada 2, só o diff desde a rodada 1 (`proposal.md`, critério do `git grep`). A rodada 1 está em `evidence/independent-review-1.md`.

Achado 1 da rodada 1: corrigido. O critério agora vale depois do archive e abre exceção para o teste que prova a rejeição de `--headroom`. Conferência: `git grep -in headroom`, fora de ADRs, CHANGELOG e mudanças, só acha `tests_python/test_structure_commands.py:136-138` e as specs `claude-headroom.yaml` e `claude-hook.yaml` (`REQ-HOOK-DISABLE`) em `.aifw/specs/current/`. O archive apaga a primeira, que fica sem requisitos (`python/aifw/specs.py:616-619`), e substitui o requisito da segunda pelo delta.

Achados novos: nenhum.

Ressalvas: nenhuma nova.

## QA

### Critérios de aceitação

1. `git grep -i headroom` só acha histórico e o teste, depois do archive: coberto. Hoje, fora de ADRs, CHANGELOG e mudanças, só há `tests_python/test_structure_commands.py:136-138` e as specs em vigor. Os três requisitos de `claude-headroom.yaml` estão em `removed` (o archive apaga o arquivo, `python/aifw/specs.py:616-619`) e o delta de `claude-hook` substitui `REQ-HOOK-DISABLE` sem perder o resto do requisito.
2. `enable`, `check` e `disable` sem requisição ao proxy nem leitura ou gravação de `settings.local.json`: coberto. `python/aifw/claude.py` não tem mais `urllib`, `http.client` nem referência a `settings.local`; `test_structure_commands.py:113-133` compara os bytes do arquivo antes e depois de `disable` e `enable`. `check` foi conferido por leitura do código.
3. `--headroom on` é opção desconhecida: coberto por `test_enable_rejects_the_removed_headroom_option` (`test_structure_commands.py:136-138`).
4. Nenhuma worktree aponta para `127.0.0.1:8787`: coberto. `evidence/keys.md` e nova busca minha em 29 `settings.local.json` (pasta principal e worktrees) por `8787`, `ANTHROPIC_BASE_URL`, `ENABLE_TOOL_SEARCH` e `headroom`: nenhuma ocorrência.
5. Suíte, lint e gates: coberto com a ressalva 1. Suíte com `uv run --isolated --locked --extra dev python -m pytest -q -n auto`: 2288 passed (igual a `evidence/tests.txt`).

Cenários: `SCN-HOOK-DISABLE` em `test_structure_commands.py:112-133`; `SCN-HOOK-DISABLE-AGENT` em `test_structure_commands.py:150-151`. Os dois passam na suíte.

### Validate e gates

`aifw validate --change remove-headroom`, uma vez, saída 2. Passaram: build, context-integrity, lint, manifest, project-map, secret-scan, session-conformance, typecheck. Falharam:

- `independent-review`: faltava a linha `Resultado:` (esperado).
- `tests`: `pytest: error: unrecognized arguments: -n`. O Python do sistema não tem `pytest-xdist`. Como o gate não rodou o diff, rodei a suíte à parte (critério 5).
- `cli-docs`: "CLI reference is stale". Causa do ambiente: no Python do sistema, `aifw` resolve para a pasta principal (`C:\Users\DarkSquash\Documents\Projetos\aifw\python`), que ainda tem `--headroom`. Com o `python/` da worktree na frente, a saída de `render()` é idêntica a `docs/cli-reference.generated.md` (diff vazio).

### Textos desatualizados

Termos procurados no projeto todo: `headroom`, `8787`, `ANTHROPIC_BASE_URL`, `ENABLE_TOOL_SEARCH`, `settings.local`, `proxy`, `health`, `ADR-0066`, `ADR-0070`, `claude enable`, `claude disable`; também `PROJECT_MAP.md`, `README.md`, `docs/`, `templates/`, `scripts/` e mensagens em `python/`.

- `docs/claude-code.md`, `HOW_TO_USE.md`, referência da CLI, `templates/claude/skills/aifw/SKILL.md`: atualizados; nada falso restante.
- ADR-0066 e ADR-0070 substituídos, ADR-0077 marcado no item 12, ADR-0086 criado. ADR-0043 item 3 (leitura de `settings.local.json` pelo `check`) já tinha saído pelo ADR-0048.
- `.aifw/specs/current/`: só mudam no archive.
- `CHANGELOG.md:9`, `:26` e `:79`: entradas ainda não lançadas que descrevem `--headroom` e a limpeza no `disable`. Ressalva 3, não defeito: a entrada nova em "Removido" (`:89`) revisa as três explicitamente e a proposta aprovada exclui mudar entradas anteriores.

### Standards

Sem violação de padrão documentado e sem smell: o código só perde linhas, `ruff` passa e o parâmetro que sobrou em `ignore_local_logs` ainda é usado pelo graphify.

### Ressalvas

1. O `validate` precisa passar antes do `spec archive`, que recusa validação com bloqueio. Rode-o num ambiente com as dependências `dev` e o `aifw` da worktree (por exemplo, `uv run --extra dev aifw validate --change remove-headroom`; não testei esse comando).
2. A entrada do CHANGELOG (`:89`) traz o passo manual das chaves, mas sem o rótulo "Atenção ao atualizar" e sem citar `aifw claude install`: o template do comando `/aifw` mudou e o `aifw claude check` passa a acusar "global /aifw command is outdated" até rodá-lo. Sugestão: acrescentar "Atenção ao atualizar: rode `aifw claude install`; `--headroom` passa a falhar como opção desconhecida."
3. As três entradas antigas não lançadas do CHANGELOG seguem descrevendo o headroom (ver acima).

Resultado: aprovado com ressalvas
