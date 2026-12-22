# Revisão independente, rodada 3

## Adversário

Modelo: Claude (fallback). Só o diff da correção da rodada 2.

A e C corrigidos. B corrigido em parte.

- 1. Provado, média: numa linha que o leitor de shell não entende (corpo com apóstrofo, por exemplo), a volta à expressão só vê o passo no começo de um trecho. Passam sem leitura: `git push -u origin b; if ($?) { gh pr create --title t --body @'⏎it's ok⏎'@ }` no PowerShell, `if git push; then gh pr create --title 'Don'\''t crash' ...; fi`, `timeout 60 gh pr create --title 'Don'\''t crash' ...` e `& "C:/x/aifw.exe" spec new x ...` com here-string. O design e a docstring dizem que um passo real nunca passa. Correção sugerida: no caminho ilegível, procurar o passo em qualquer ponto do texto.

Ressalvas: crase que fecha uma substituição no fim da linha é lida como continuação; `$url = gh pr create ...` no PowerShell não é visto.

Resultado: reprovado

Terceira reprovação: a revisão para e o caso vai para a pessoa (regra de rodadas da skill).
