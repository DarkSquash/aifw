# Migration — cascade-new-roles

- Instalar o Antigravity CLI (`agy`) e fazer login uma vez de forma interativa (passo da pessoa).
- `aifw claude enable` regenera os subagentes (`aifw-security`, `aifw-tester` novos; `aifw-adversary` alterado).
- Sem `agy`, nada quebra: o adversário cai para o Claude com `model: opus`.
- Regra do projeto "merge é sempre do usuário" passa a "merge é do Merger, exceto L3 CRITICAL" quando este PR entrar na main e o agente estiver criado na Multica; atualizar as instruções do projeto e a memória.

## Verificação após a entrada em vigor

Os três critérios da seção de mesmo nome do `proposal.md` não rodam antes do merge. Ninguém os marca como `passed` sem execução.

- Neon real e login (SCN-ROLES-NEON-OK com `agy` de verdade, SCN-ROLES-SECURITY-LOGIN): a pessoa instala e loga o `agy` na máquina dela; depois, uma sessão do Claude Code neste repositório roda uma revisão L2 CRITICAL e o `aifw-security` sobre um diff de login de teste (senha sem hash no back, token em localStorage no front) num repositório descartável. Registro na issue PRAC-13 da Multica.
- Merger (SCN-ROLES-MERGER-L2, SCN-ROLES-MERGER-L3C): a pessoa cria o agente Merger na Multica com o texto de `docs/merger.md`; depois, a sessão abre um PR L2 de teste e um L3 CRITICAL de teste neste repositório e atribui as issues ao Merger. Registro na issue PRAC-15.
