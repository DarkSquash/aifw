# Revisão independente

A rodada 1 está em `evidence/independent-review-1.md`: o adversário não achou defeito provado, e o Security provou um, corrigido nos commits `8b739c5` e `5fa5633`.

## Security

Modelo: Claude (fallback, Neon indisponível); conversation_id: não se aplica

Rodada 2, só a correção da rodada 1. Achados provados: nenhum.

- Achado 1 da rodada 1 corrigido: todo atributo entra na lista de nomes, também quando a base é chamada ou índice. Os dois casos têm teste, e o arquivo de teste passa (20).
- Ressalva 1 da rodada 1 corrigida para `timeit`, `cProfile`, `runpy` e `.evaluate(`, com teste para cada um.
- As duas mudanças só acrescentam detecção.

Ressalvas:

1. Baixa: a lista de código rodado em string é parcial (`profile.run`, `pdb.run`, `execute_script`, `evaluate_handle`, `add_init_script`). Vista por leitura.
2. Baixa: `f().http.client.X` não casa; caso pouco realista.
3. Pontuação em `docs/claude-code.md` e no ADR-0083.
4. Seguem abertas da rodada 1: o tempo do hook com script perto de 1 MB e a conferência de vulnerabilidades de `pytest-xdist` e `execnet`.

## QA

Revisor único em L2 CRITICAL depois do Security e do adversário: Standards e Spec.

Gates: `aifw validate --change lean-flow`, com `.venv/Scripts` na frente do `PATH`. Todos os gates passam (`tests`, `build`, `cli-docs`, `context-integrity`, `lint`, `manifest`, `project-map`, `secret-scan`, `session-conformance`, `typecheck`); o único bloqueio é este arquivo sem a linha `Resultado:`, que a linha abaixo fecha. A primeira execução, sem o `.venv` no `PATH`, falhou no gate `tests` com `unrecognized arguments: -n`, porque o `python` do sistema não tem `pytest-xdist`. É o efeito que o ADR-0083 já declara (quem clona roda `uv sync --extra dev`), não defeito do diff.

Critérios da proposta:

| Critério | Evidência | Estado |
| --- | --- | --- |
| `tools:` com a lista exata, sem Agent nem MCP | `templates/claude/agents/aifw-executor.md` e `aifw-quick.md` (linha `tools:`); `tests_python/test_role_subagents.py::test_executors_declare_a_limited_tool_list` (SCN-SUBAGENTS-EXECUTOR-TOOLS), passa no gate | coberto |
| Executor real com menos de 35 mil tokens | `evidence/context.md`: antes 66.022; depois não medido | NÃO provado (pendência declarada) |
| Suíte em paralelo passa 3 vezes no PC, mais rápida que em série, tempos em `evidence/` | `evidence/tests-parallel.txt` (2210 passed em 63,6 s, 68,6 s e 100,2 s) contra `evidence/tests-serial.txt` (2210 passed em 296 s); o gate `tests` passou de novo em paralelo nesta revisão | coberto no Windows |
| Idem no Linux | só a CI do PR | NÃO provado (pendência declarada) |
| Script que só grava "socket"/"requests" não pede; import ou uso pede | `tests_python/test_hook_network_text.py` (SCN-HOOK-NETWORK-TEXT e -IMPORT: texto, comentário, import, `from`, uso por atributo, sintaxe inválida, `RUNS_PROGRAMS`, `timeit`/`cProfile`/`runpy`/`.evaluate`, JavaScript inalterado); `python/aifw/shell.py::python_names` e `inline_script` | coberto |
| CI uma execução por envio a PR; jobs `verify` mantêm o nome; `main` segue rodando | `.github/workflows/ci.yml`: `push: branches: [main]`, `pull_request` intacto, nomes dos jobs sem mudança no diff | só provável na CI do PR (leitura do YAML confere) |

Artefatos derivados: ADR-0083 novo e emenda no ADR-0037; `CHANGELOG.md` com aviso de atualização (`aifw claude enable`, `uv tool install --force .`, `uv sync --extra dev`); `README.md`, `HOW_TO_USE.md` e `docs/claude-code.md` com `-n auto` e a tabela de subagentes; `uv.lock` com `pytest-xdist` 3.9.0 e `execnet`; `.claude/settings.json` com `Monitor` no matcher; `.gitignore`; `PROJECT_MAP` e `context-integrity` passam. O repositório não tem índice de ADRs a atualizar (o ADR-0082 também não consta em nenhum).

Spec: todo requisito (REQ-HOOK-NETWORK-USE, REQ-SUBAGENTS-EXECUTOR-TOOLS) tem cenário, teste, design e ADR em `traceability.yaml`. Não vi comportamento sem pedido: `.claude/settings.json` e `.gitignore` são o efeito do `aifw claude enable`, explicado em `design.md`. Nada implementado errado que eu possa mostrar.

Standards: `ruff` (gate `lint`) passa. O diff segue o que o repositório faz (regex módulo-nível, testes em `tests_python/` com marcador de cenário, ADR e CHANGELOG em português). Smells, só de juízo: `python_names` monta `f"{node.module}.{a.name}"` com `node.module` `None` em import relativo (gera "None.x", inofensivo); `-n auto` fica duplicado em gate, CI e três docs, aceitável porque o ADR explica por que não vai ao `addopts`.

Ressalvas:

1. O critério de menos de 35 mil tokens do executor segue sem medida; só uma sessão nova prova. Declarado em `evidence/context.md`; medir na primeira sessão nova e registrar antes ou logo depois do merge.
2. Linux e a contagem de execuções da CI dependem do PR; o merge deve esperar os dois jobs `verify` verdes.
3. A variância de 65 a 102 s entre as três execuções paralelas não foi explicada; sem falha intermitente nas três.
4. Risco de nível já anotado em `design.md` (o classificador deriva L3 por `.aifw/gates.yaml` e `ci.yml`): o merge fica com a pessoa.
5. As ressalvas abertas do Security (tempo do hook perto de 1 MB, vulnerabilidades de `pytest-xdist`/`execnet`) continuam abertas.

Resultado: aprovado com ressalvas
