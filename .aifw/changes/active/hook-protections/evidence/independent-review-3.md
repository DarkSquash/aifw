# Revisão independente — hook-protections, rodada 3

Diff revisado: `4f11849..41b899c`. As seções foram devolvidas pelos revisores em paralelo e gravadas pela sessão principal, resumidas sem mudar achado, severidade nem resultado. Os achados da rodada 2 foram conferidos como corrigidos. Esta é a terceira reprovação: o caso vai à pessoa.

## Security

Modelo: gemini-4-neon-high; conversation_id: a349003f-df65-4810-a516-cb1000125665. Só por leitura.

1. Média. No PowerShell, `Write-Host "len: $env:OPENROUTER_API_KEY.Length"` e a string sozinha mostram a chave inteira e passam: `.Length` direto dentro das aspas é texto. Veio da correção da rodada 2.

Ressalvas: bloco PowerShell com a chave colada (`if ($?){ Write-Host $env:API_KEY }`) deixou de ser negado; expressões compostas (`[Math]::Min`, `-join`, `"Key: " + $env:X`) passam; `($env:API_KEY).Length` e `($env:API_KEY) -ne ""` são negados sem mostrar valor; `");"` entre aspas pode virar separador; `cd ~ && cat ./.npmrc` passa; outras formas raras.

Resultado: reprovado

## Adversário

Modelo: gemini-4-neon-high; conversation_id: a962e968-57ea-420c-90d4-fd6a508d6df7. Comandos rodados contra `origin/main` e `4f11849`.

1. Média. O mesmo achado da Security, confirmado por execução com uma variável de teste: `"len: $env:ADV_DUMMY.Length"` imprime o valor.

Nenhum comando ficou mais livre que a `origin/main` fora das exceções do critério 8.

Ressalvas: shell aninhado em bloco (`{ bash -c 'echo $GH_TOKEN'; }`) e chave colada passam e eram negados na rodada 2; `($env:API_KEY).Length` e `$env:API_KEY.StartsWith("sk-")` são negados sem mostrar valor; `echo "Set \$env:API_KEY"` no bash é negado; `cd ~ && cat ./.npmrc` passa; duas expressões são quadráticas em sequências artificiais de milhares de espaços.

Resultado: reprovado
