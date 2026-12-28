# Revisão independente

## Adversário (rodada 2)

Modelo: gemini-4-neon-high; conversation_id: 307eff12-e23e-40ce-bac9-732fff7f250d

Escopo: diff desde a rodada 1 (commit 13249a1) e os três achados dela. Decisões medidas com o hook novo e o da `main`, na sessão principal, com um revisor (`aifw-adversary`) e com impasse `OPEN` simulado (`load_cases` substituído), numa cópia temporária do projeto de teste.

Achados da rodada 1:

- Achado 1: resolvido em parte (ver achado 2 abaixo).
- Achado 2: os três comandos deixaram de ser negados, mas a correção criou o achado 1 abaixo.
- Achado 3: resolvido no cenário do delta e no design.
- R4: `REQ-HOOK-GIT-EXEC` confere (`git config` livre na sessão principal e negado ao revisor; `.git/config` e `.git/hooks` negados). `test_removed_options_are_accepted_and_ignored`: 4 passaram.

### Achado 1 (média): a correção libera comandos que a `main` nega

`python/aifw/shell.py:493-498`. Com `-S` colado ao valor, ou com `--split-string=valor`, o leitor não acha programa nenhum (`name` vazio). A exclusão nova tira a linha de `secret-read` e ela vira `read-only`, sem mutação, então `control_target` e o impasse não a veem. Medido (`main` -> novo), igual na sessão principal, no revisor e no impasse:

| Comando | `main` | novo |
|---|---|---|
| `env -S'rm .claude/settings.json'` | deny | sem objeção |
| `env --split-string='rm .claude/settings.json'` | deny | sem objeção |
| `env -S'cat .env'` | deny | sem objeção |
| `env -S'git push origin main'` | deny | sem objeção |
| `env -S'python fix.py'` | deny | sem objeção |
| `env -Sprintenv`, `env -SX=1` (imprimem o ambiente inteiro) | deny | sem objeção |

- Contraria a proposta, linha 28 ("Nenhuma decisão fica mais livre"; fora dos comandos comparados, "só a leitura que traz um comando dentro de uma configuração"). O ADR-0103 aceita a forma com espaço (`env -S 'git push origin main'`), que a `main` já não via; estas a `main` negava.
- O teste novo (`tests_python/test_hooks.py`, `"env -S'echo hi'"`) fixa o comportamento mais livre: a `main` negava esse comando, e o achado da rodada 1 só citava as formas com `--split-string`.
- Correção sugerida: em um só lugar, ler `-Svalor` e `--split-string=valor` como `-S valor`. Assim caem no mesmo caminho da forma com espaço (mutação desconhecida, núcleo fixo negado). Não testada.

### Achado 2 (baixa): o registro do risco aceito não cobre `env -S`

`proposal.md:28` e `docs/decisions/ADR-0103-drop-opaque-and-scope-options.md:30`. A correção do achado 1 diz que R2 passou a ser registrado. O `design.md` cita `env -S`; a proposta diz que só fica mais livre o comando dentro de uma configuração, e o ADR liga a perda ("Antes, a marca de ilegível negava") a configuração do git, variável e `script-shell`, citando `env -S` só com um push que já não era visto. Medido: `env -S 'rm .aifw/changes/x/approval.md ./cat'` é `deny` na `main` e sem objeção no novo, na sessão principal, no revisor e no impasse. O comando em si é forja, fora do modelo de ameaça; o defeito é só no texto. Correção: citar `env -S` na proposta e no ADR.

### Ressalvas

- O `statement` de `REQ-HOOK-UNREADABLE-CODE` ainda diz que o que "ainda não existe" é ilegível, e `printf 'import os' > newmod.py && python -m newmod` não é marcado `opaque` (medido). O cenário e o design já restringem a script rodado pelo caminho; a decisão não muda.
- `env -iS'echo hi'` continua negado como leitura de segredo, igual à `main`.
- `traceability.yaml` aponta `test_indirect_code.py` para `REQ-HOOK-GIT-EXEC`; segundo o revisor externo, o teste só confere o tipo `git-local`, sem a negação ao revisor (não conferi o teste; o comportamento eu medi).
- A impressão do ambiente por `env -Sprintenv` e `env -SX=1` vem da semântica do GNU `env`; não a executei, porque o hook instalado negou um comando desse tipo. A decisão do hook foi medida por `handle`.

Resultado: reprovado
