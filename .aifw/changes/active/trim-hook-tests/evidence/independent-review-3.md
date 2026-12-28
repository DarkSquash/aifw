# Revisão independente

## Adversário (rodada 3)

Modelo: gemini-4-neon-high; conversation_id: c8cf0aee-7949-4f03-bf91-958ea6fa7b00

Escopo: diff desde a rodada 2 (`split_env` em `python/aifw/shell.py`, testes e textos) e os dois achados dela. Decisões medidas com `aifw.hooks.evaluate` (revisor: `hooks.handle` com `agent_type` `aifw-adversary`) no hook novo e no da `main`, sobre o projeto de teste.

Achados da rodada 2:

- Achado 1: resolvido em parte. Os comandos da tabela são lidos de novo: `rm` do núcleo fixo, `cat .env`, `env -Sprintenv` e `env -SX=1` negados; `git push origin main` pede (a `main` negava, agora segue a regra do push); `env -S'bash fix.sh'` pede como `bash fix.sh`. Sobram os achados 3 e 4.
- Achado 2: resolvido. `env -S 'rm .aifw/changes/x/approval.md ./cat'` é `deny` na `main` e no novo, e a proposta e o ADR registram que o texto de `env -S` é lido como o comando.

### Achado 1 (média): aspa aberta dentro do texto de `env -S` apaga a leitura da linha inteira

`python/aifw/shell.py:644`. O `lex` do texto interno levanta `ValueError`, `segments` devolve `None` para a linha toda, e linha ilegível agora roda sem pedir. O GNU `env` falha nesse texto, mas o comando depois de `;` roda. Proposta, linha 28 ("nenhuma decisão fica mais livre"). Criado por esta correção.

| Comando (`main` -> novo) | Decisão |
|---|---|
| `env -S "echo don't"; cat .env` | deny -> sem objeção |
| `env -S "echo don't"; git push origin main` | ask -> sem objeção |
| `env -S"echo don't"` | deny -> sem objeção |
| revisor: `env -S "echo don't"; rm src/app.py` | deny -> sem objeção |

Correção sugerida (não testada): em `split_env`, capturar o `ValueError` e deixar a palavra como está (`i += 1`).

### Achado 2 (baixa): o `-S` do `sudo` depois de `env` é lido como `env -S`

`python/aifw/shell.py:642`. A condição aceita qualquer `env` antes da opção, mesmo com outro wrapper no meio. `env sudo -SE git push origin main`: `-SE` vira o programa `e`; `ask` na `main`, sem objeção no novo. `env sudo -Sn cat .env`: deny -> ask. Criado por esta correção. Forma rara. Correção sugerida (não testada): exigir que o último wrapper antes da opção seja `env`.

### Achado 3 (baixa): `env -S` depois de `(` ou `then` não é lido

`python/aifw/shell.py:642`. `program_at` não pula `(` nem `then`, então o texto não é expandido (proposta, linha 15: "O texto de `env -S` passa a ser lido como o próprio comando").

- `(env --split-string='rm .claude/settings.json')`: deny -> sem objeção.
- `if true; then env --split-string='rm .claude/settings.json'; fi`: deny -> sem objeção.
- `(env -S 'git push origin main')`, `if true; then env -S 'git push origin main'; fi` e `(env -S'cat .env')`: sem objeção nas duas versões (requisito parcial, sem regressão).

### Achado 4 (baixa): token impresso por `env -S` deixa de ser negado

`python/aifw/shell.py:293-336`. `shows_secret` lê o texto bruto, sem `split_env`, e a linha deixou de cair em `prints_environment`. `env -S"echo $API_TOKEN"` e `env -S'echo ${API_TOKEN}'`: deny -> sem objeção; `echo "$API_TOKEN"` segue negado. É forma improvável como erro do agente; sozinho, poderia ser aceito como risco no ADR-0105.

### Ressalvas

- `CHANGELOG.md:15` se contradiz: lista `env -S` entre as marcas cujo "comando escrito no valor de uma delas não é visto" e, adiante, diz que o conteúdo de `env -S` é lido como o comando.
- Não reproduzidos, só do revisor externo (leitura do código): `if true; then env -S 'aifw spec archive x'; fi` não exigir a leitura de `mudancas.md`; `DIR=foo/env sudo -SE ...` cair no achado 2.
- Sem laço ou exceção além do achado 1 nos casos medidos (`env -S`, `env -S ''`, `env -S -S -S`, `--split-string=`, `env -S` aninhado). `env grep -S`, `env sort -S` e `git log -S` não mudam.
- `env -S 'echo a; rm .claude/settings.json'` passa de deny a sem objeção; está certo, porque o GNU `env -S` entrega `;` e o resto como argumentos do `echo`.
- A suíte não foi rodada.

Resultado: reprovado
