# Revisão independente: Hook com menos bloqueios por engano

As rodadas anteriores estão em `evidence/independent-review-1.md` a `independent-review-5.md`, e as duas primeiras do QA em `independent-review-6-qa.md` e `independent-review-7-qa.md`.

## Security

Modelo: Claude (fallback; o `agy` esgotou 600 s). Rodada 1 reprovada (S1 a S4). Rodada 2, commit 65ef892: S1 a S4 fechados em 1.224 comandos e 122 variantes, nenhum achado provado. O código mudou depois disso, nas correções das rodadas 2 a 5 e da primeira rodada do QA, e o `aifw-security` não reviu essas correções.

## Adversário

Rodadas 1 a 3 com Claude (fallback); 4 e 5 com gemini-4-neon-high. As cinco terminaram com achado provado. Os da rodada 5 (A, B e C) e a ressalva dela foram corrigidos depois, com testes, e o adversário não reviu essa última correção.

Decisão da pessoa em 26/12, depois da rodada 4: uma quinta conferência, sem sexta. O que ficasse mais fraco que a main seria corrigido, as formas raras seriam registradas como limite no ADR-0096, e o trabalho seguiria para o QA.

