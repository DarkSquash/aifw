# Revisão independente — skill-gate

Modelo externo dos revisores Security e Adversário: gemini-4-neon-high (Antigravity CLI). Rodadas anteriores em `evidence/independent-review-1.md`, `-2.md` e `-3.md`.

## Security

Aprovado na rodada 2 (conversa 2bc0d61f-dd0f-4c4d-b1f9-e8de7d2564ed): S1 e as ressalvas da rodada 1 fechados, nenhum achado provado.

Ressalvas de borda, aceitas: relógio atrasado adia a liberação da terceira tentativa; se apagar o temporário também falhar, a exceção escapa; um hook do usuário que comece por `aifw-skills ` é tratado como do AIFW.

## Adversário

Rodada 4 (conversa c8d1fecf-9395-40d3-b7be-75d7e007ff9a), sobre `evidence/round4.diff`: nenhum achado provado. O achado da rodada 3 foi fechado, e a comparação com as versões anteriores, em 65 formas de cada comando, não mostrou perda de cobrança.

Ressalvas:

1. Os ramos novos da regra de texto não tinham teste próprio: dois casos acrescentados depois desta rodada.
2. Caminho entre aspas numa linha que o leitor não entende não é cobrado, como antes.
3. `$r += gh pr create`, `[string]$u = gh pr create` e `return gh pr create` não são cobrados no PowerShell, como antes.
