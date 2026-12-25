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

## QA

Seção devolvida pelo revisor, que não pôde gravar neste worktree, e gravada pela sessão principal, resumida sem mudar achado nem resultado. Conferido em `6f66f24`, diff completo contra a `main`.

Gates: `aifw validate --change hook-protections` passou em todos, inclusive `tests`, menos `independent-review`, por falta da linha `Resultado:`. Critérios 1 a 8 e os 10 cenários da spec cobertos.

Achado provado: `docs/claude-code.md` e `REQ-HOOK-PRODUCTION-DEPLOY` diziam que a forma local ou simulada dos deploys não pede, mas `kubectl apply --dry-run=client`, `helm upgrade --install --dry-run`, `firebase deploy --dry-run`, `az webapp up --dryrun` e `az deployment group create --what-if` pedem. O erro é do texto; nas ferramentas antigas o comportamento é o de antes.

Ressalvas: o CHANGELOG não citava o push sem destino com pasta ou branch não resolvida; a medição nos comandos reais é anterior a `5b4ccf3`; `grep ); .env` fica mais livre que a `main` (erro de sintaxe, está no ADR); `traceability.yaml` liga cenários de `#` e SCN-AUTONOMY-SECRETS também a TEST-PROTECT, que não os exercita; REQ-HOOK-ASK-DELETE-INSTALL cita só "deploy de produção"; `wrangler deploy` já pedia antes do ADR-0093; `secrets.py` fora dos `paths`; possível duplicação entre o leitor de shell da regra de tela e o lexer; testes nomeados pela rodada.

## QA, segunda passagem

Conferido em `f396117`, só os textos corrigidos. As frases novas são verdadeiras, menos por uma omissão: `serverless deploy --noDeploy` também não pede, e o ADR-0093, `docs/claude-code.md` e o delta citavam só Wrangler, Supabase e AWS. Nada mais ficou falso; as ressalvas 1 e 6 da primeira passagem foram corrigidas.

Resultado: reprovado
