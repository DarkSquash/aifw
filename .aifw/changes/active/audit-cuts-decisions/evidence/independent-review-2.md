# Revisão independente — audit-cuts-decisions (rodada 2)

Só o `aifw-adversary`, que reprovou a rodada 1, revisou a correção: o diff `44aa11c..e764835` e os achados da rodada 1. Devolveu a seção na resposta e o orquestrador transcreveu. O Neon estava indisponível, e ele rodou no modelo de reserva.

## Adversário (rodada 2)

Modelo: Claude (fallback); conversation_id: n/a.

Escopo: `routing.changed_files`, a chamada no hook de pedidos, os testes novos, ADR-0076, CHANGELOG e `docs/routing.md`, contra o achado 1 e as ressalvas 1 e 3 da rodada 1. Cenários em pastas temporárias com o `.venv` do worktree.

### Achados

1. **A lista de bases chega ao `git diff` do `added_text` e derruba o avaliador no hook sempre que o diff tem um arquivo que não é documentação.** Severidade: alta. É regressão da correção.
   - Onde: `python/aifw/assessment.py`, `added_text`, em `git(root, "diff", base or "HEAD")`. Com `base=[None, x]` a lista vai inteira como argumento do processo. O caminho é `assess`, `diff_triggers`, `added_text`. `diff_triggers` só captura `AifwError`, e o `TypeError` sobe até o `except Exception` do hook.
   - O que contraria: REQ-ASSESSOR-DIFF-BASE.
   - Cenário: repositório com `main`, um commit com `app.py` e depois `app.py` alterado na árvore; em seguida, um pedido pelo hook. Falha na branch de trabalho e também na própria `main`, onde o hook passa `[None, None]`.
   - Resultado errado: o contexto do hook vira "avaliador de tarefas indisponível (expected str, bytes or os.PathLike object, not list)". Não há caminho nem piso.
   - Por que os testes da mudança não pegam: todos mexem só em `CONSTITUTION.md`, que é documentação; a lista de código fica vazia e `added_text` nunca roda.
   - Correção mínima: `added_text` trata a lista do mesmo jeito que `changed_files`, e um teste com arquivo de código no diff pelo hook.

### Ressalvas

1. Sem o achado, a correção do piso está certa: `diff_floor` com a lista dá L3 no cenário da rodada 1, e o teste parametrizado cobre os casos pedidos. Quando um dos diffs falha, o código cai no `ls-files`, o fallback antigo.
2. `change classify --diff` e `change assess --diff`, com e sem `--base`, não mudaram.
3. As frases novas do ADR-0076, do CHANGELOG e de `docs/routing.md` batem com o código, inclusive a de `aifw validate --level L2` sem `--change`.

Não verificado: a suíte completa, o Linux, e HEAD destacado e históricos sem relação depois da correção.

Resultado: reprovado
