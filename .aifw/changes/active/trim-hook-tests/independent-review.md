# Revisão independente

## Adversário (rodada 4)

Modelo: gemini-4-neon-high; conversation_id: 69160af7-25d8-45ae-bc14-bb76c04c284d

Escopo: diff desde a rodada 3 (`split_env` removido, `env_splits` de volta em `python/aifw/shell.py`, testes e textos) e os quatro achados dela. Decisões medidas no hook novo e no da `main` sobre cópias do projeto de teste: `aifw.hooks.evaluate` na sessão principal (36 comandos dos achados mais uma grade de prefixos, formas de `env -S`, textos e sufixos, 2.721 comandos) e `aifw.hooks.handle` com `agent_type` `aifw-adversary` (os 36 comandos). Os 36 foram repetidos com a política deste repositório, sem nenhuma decisão diferente da `main`. `pytest -k env_split` em `test_hooks.py` e `test_indirect_code.py`: 8 passaram.

Achados da rodada 3, todos resolvidos: nos 36 comandos, novo e `main` decidem igual, na sessão principal e no revisor.

- Achado 1 (aspa aberta): resolvido. `env -S "echo don't"; cat .env` deny, `...; git push origin main` ask, `env -S"echo don't"` deny, `...; rm src/app.py` deny no revisor; idem com `&&`, `|`, quebra de linha e `--split-string=`.
- Achado 2 (`-S` do `sudo`): resolvido. `env sudo -SE git push origin main` ask, `env sudo -Sn cat .env` deny, também com `DIR=foo/env` e `nice`.
- Achado 3 (`(` e `then`): resolvido. `(env --split-string='rm .claude/settings.json')` e a forma com `if ... then` voltam a `deny`. `(env -S 'git push origin main')` segue sem objeção, como na `main`.
- Achado 4 (token impresso): resolvido. `env -S"echo $API_TOKEN"` e `env -S'echo ${API_TOKEN}'` voltam a `deny`. `env -S "echo $API_TOKEN"` segue sem objeção, como na `main`.

Nenhum achado provado dentro do escopo.

### Ressalvas

- Única decisão mais livre da grade, fora do modelo de ameaça (ADR-0034, ADR-0096): `PAGER=x env -iS '' rm .claude/settings.json` é `deny` na `main` e sem objeção no novo (idem `PAGER=x env sudo -SE '' rm ...`, que medi mas cujo `rm` o `sudo` não chegaria a rodar, pela leitura do comando). Sem o `PAGER=x`, as duas versões negam. A causa é a saída de `exec_environment` (item 7), não a volta de `env_splits`: `-iS` não é reconhecido por `env_splits`, `''` é lido como o programa, e a marca do `PAGER=x` era o que negava. Exige um argumento vazio depois de `-iS`, que não é erro plausível de agente. A linha 28 da proposta ("fica mais livre só a leitura...") não vale para esta forma. Não executei o comando no GNU `env`.
- `docs/decisions/ADR-0103-drop-opaque-and-scope-options.md:31`: depois de juntar `env -S` a `eval`, o trecho "Antes, a marca de ilegível negava a linha... Agora, se a linha em si só lê, ela roda" pode ser lido como valendo também para `env -S`, cuja marca ficou (linha 21).
- `.aifw/changes/active/trim-hook-tests/evidence/compare-main.md`: a repetição da comparação é atribuída à correção da "rodada 2"; o texto não diz se ela foi refeita depois da volta de `env_splits`.
- Do revisor externo, por leitura: os testes novos não trazem os comandos dos achados 3 e 4 (o código voltou igual ao da `main`, e a medição acima os cobre); o status do ADR-0034 diz que "as marcas de ilegível saíram" sem ressalvar a de `env -S`.
- A suíte inteira não foi rodada.
