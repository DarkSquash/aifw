# ADR-0097: Espera do agy nos revisores externos passa a 20 min

- Status: accepted
- Date: 2026-12-26
- Impact: L1
- Change: `agy-wait-20min`, PRAC-63
- Emenda: ADR-0078 (limite e repetições da espera)

## Contexto

O [ADR-0078](ADR-0078-review-delays.md) deu 600 s ao `agy`. Em 25/12 algumas revisões já levaram 8 a 9 min. Em 26/12, duas com diff de 87 KB foram cortadas aos 10 min com o `agy` ainda gerando a resposta: leram os arquivos em cerca de 1 min, e uma única resposta levou mais de 4 min numa e quase 6 na outra. Com `timeout 1200`, o `agy` respondeu com sucesso em 328 s e 271 s (PRAC-62).

## Decisão

`aifw-security` e `aifw-adversary` rodam o `agy` com `timeout 1200`, e o laço de até 165 s se repete até 8 vezes (8 x 165 = 1320 s, acima do limite). O resto do ADR-0078 continua: tempo esgotado vai direto para "Neon indisponível", sem nova tentativa.

## Consequências

- Se o `agy` travar de verdade, o fallback para o Opus demora até 20 min, contra 10 de antes.
- O `--print-timeout` do `agy` tem padrão 0 (sem limite): o corte é o do `timeout`.
- Um Bash com `run_in_background` rodou `timeout 1200 sleep 660` dentro de um subagente, neste PC, sem corte: código de saída 0 em 661 s, esperado em 4 chamadas do laço.
- O texto dos dois subagentes mudou: rode `aifw claude enable` depois de atualizar.

## Reversão

Reverter o commit e rodar `aifw claude enable`.
