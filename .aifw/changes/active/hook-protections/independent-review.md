# Revisão independente: hook-protections, rodada 5

Conferência final, restrita à correção dos dois achados da rodada 4 (`9c33225..5b4ccf3`), como a pessoa decidiu em 2026-12-25 (opção 1). As rodadas anteriores estão em `evidence/independent-review-1.md` a `-4.md`. A Security aprovou na rodada 4, sem achado provado. A seção abaixo foi devolvida pelo revisor e gravada pela sessão principal, resumida sem mudar achado nem severidade.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: c26013d7-a81a-42bf-b8e1-0fa9b7f1f32f. O Gemini revisou só por leitura; o invólucro rodou as duas árvores e 148 testes direcionados.

Os dois achados da rodada 4 foram corrigidos e se comportam como a `origin/main` (1e936ef). Nenhum achado provado; nada mais livre que a `origin/main` nos casos testados.

Ressalvas, todas de forma rara ou artificial:

1. `Write-Host $("Key: " + $env:X_API_KEY)` passa, como na main; o ADR não citava o corpo de `$( )`.
2. `"Key: $env:API_KEY" + ""` passa, como na main.
3. `Get-ChildItem "C:\x\"; (cd sub); git push --force origin "main"` não é separado, como na main; o limite do ADR descrevia só o `);` logo depois do caminho.
4. `GLUED_SEPARATOR` é quadrática em muitos `\"` soltos: 10000 levam 1,76 s.

Depois desta seção, o texto dos limites do ADR-0093 passou a cobrir as ressalvas 1 e 3.
