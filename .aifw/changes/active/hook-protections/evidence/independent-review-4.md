# Revisão independente — hook-protections, rodada 4

Rodada extra autorizada pela pessoa em 2026-12-25, restrita à regra de segredo na tela. Diff revisado: `41b899c..9c33225`. As seções foram devolvidas pelos revisores em paralelo e gravadas pela sessão principal, resumidas sem mudar achado, severidade nem resultado.

## Security

Modelo: gemini-4-neon-high; conversation_id: 7245ccdf-ab76-4dfa-80b4-834077a92f1f. Só por leitura. O achado da rodada 3 foi corrigido. Nenhum achado provado.

Ressalvas: `'Key: ' + $env:X_API_KEY` com aspas simples passa, e o ADR diz que expressão que começa numa string é vista; `Write-Host len=$env:X_API_KEY.Length` sem aspas passa; `Write-Host (-not [string]::IsNullOrEmpty($env:API_KEY))` e `Write-Host ($env:API_KEY -ne '')` são negados sem mostrar valor; formas raras.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 26debc97-b5c2-4633-9fc9-71f94736049d. Comandos rodados contra `origin/main` e `41b899c`. O achado da rodada 3 foi corrigido.

1. Média-baixa. Checagem de existência concatenada passou a ser negada sem mostrar o valor: `"X: " + [bool]$env:X_API_KEY`, `"set: " + !$env:API_KEY`, `"set: {0}" -f [bool]$env:API_KEY`, `"present: " + [string]::IsNullOrEmpty($env:X_API_KEY)`.
2. Baixa, forma artificial. `grep "a\"); \"b" .env` pede; a `origin/main` nega. `GLUED_SEPARATOR` não entende `\"`.

Separador colado a `)`: em 8100 combinações, nada mais livre que a `origin/main` com aspas e parênteses balanceados.

Ressalvas: as da Security, mais `cd ~ && { cat .npmrc; }` e `bash -c "echo \"$GH_TOKEN\""`, que passam, e `if($env:GH_TOKEN){...}` com captura, que é negado.

Resultado: reprovado
