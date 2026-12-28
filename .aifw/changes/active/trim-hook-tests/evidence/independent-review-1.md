# Revisão independente, rodada 1

Feita em 28/12/2026 sobre o diff contra a `main` depois do merge do PR 88. As seções abaixo resumem o que cada revisor devolveu.

## Security

Modelo: gemini-4-neon-high; conversation_id: f03d0cb7-c537-4c1d-a3be-c7ca9ca997a3

Achados provados dentro do modelo de ameaça: nenhum. Ressalvas:

- R1. Passam de negado para sem objeção as linhas de leitura que levam um comando com o nome do núcleo fixo dentro de uma configuração: `git -c core.fsmonitor="rm .claude/settings.json" status`, `git -c pager.status=... -p status`, `git -c diff.external=... diff`, `env GIT_PAGER=... git -p status`, `env GIT_EXTERNAL_DIFF=... git diff`, `npm --script-shell ./x.sh run noop -- .claude/settings.json`. A linha vira leitura e `control_target` não é chamado. O ADR-0103 não listava a perda.
- R2. O mesmo com `env -S 'rm .aifw/changes/x/approval.md ./cat'` e afins.
- R3. Com impasse aberto, deixam de pedir `git -c core.fsmonitor=./fix.sh status`, `GIT_EXTERNAL_DIFF=./fix.sh git diff`, `BASH_ENV=./fix.sh bash -c true`, `LD_PRELOAD=./fix.so ls`, `PYTHONSTARTUP=./fix.py pytest` e `npm --script-shell ./fix.sh run noop`.
- R4. `REQ-HOOK-GIT-EXEC` contradiz o código e não estava no delta. Corrigir antes do merge.
- R5. `npm --script-shell bash publish` não é visto como publicação, igual à `main`.

Sem brecha no restante: revisores iguais ou mais rígidos, push e merge com configuração na linha passaram a pedir, sem dependência nem segredo novo.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 27d1becd-1d48-439d-8756-4fdae0678d17

1. Média. O critério "Nenhuma decisão fica mais livre" não se cumpre para os casos de R1 e R3. A correção pode ser só de texto (critério e ADR).
2. Baixa, regressão. `env --split-string='echo hi'` e `env --split-string=ls` passaram a ser negados como leitura de segredo.
3. Baixa. `printf 'import os' > newmod.py && python -m newmod` deixou de ser `opaque`, e o caso saiu dos testes, contra o texto do delta. A decisão final não muda.

Ressalvas: `npm --script-shell ./sh publish` roda como na `main`; o teste das opções não cobria `changeScope` `allow` e `off` nem `opaqueCode: allow`.

Resultado: reprovado

## Correções

- Achado 1, R1, R2 e R3: critério, design e ADR-0103 passam a registrar a perda como risco aceito. É comando escrito dentro de uma configuração, fora do modelo de ameaça do ADR-0034 e do ADR-0096.
- Achado 2: corrigido no código, com teste.
- Achado 3: texto do delta e do design ajustados.
- R4: `REQ-HOOK-GIT-EXEC` entrou no delta.
- Ressalva do teste das opções: casos acrescentados.
- R5 e `npm --script-shell ./sh publish`: sem mudança, limite que já existia.
