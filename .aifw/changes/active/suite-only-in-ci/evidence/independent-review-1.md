# Revisão independente — suite-only-in-ci, rodada 1

Diff revisado: commit 1041a60. Modelo externo: gemini-4-neon-high.

## Security

Conversa b220261f-b2df-4c23-ad85-48fda178f1b0.

1. Provado, severidade baixa a média: em `python/aifw/hook_session.py`, `idle` devolve falso com nível desconhecido, então, sem o gate `tests`, `aifw validate --change "$CHANGE"`, `--lev L1`, `--ch x` e `--change x && aifw spec archive x` ainda contam como verificação.

Sem achado: nenhuma decisão de permissão mudou em `python/aifw/shell.py`; sem travessia de caminho, segredo ou dependência nova.

Ressalvas: flags repetidas (o hook usa o primeiro `--level`, o argparse o último); `revisao.md` não cobre dois revisores reprovando juntos.

## Adversário

Conversa f0ef5ce2-4588-442b-8bb8-90550e5ffee6.

1. Alta: `REQ-HOOK-BACKGROUND-VERIFICATION` ficou falso e o delta não o altera.
2. Média-alta: o mesmo defeito 1 do Security.
3. Média: a fixture de módulo de `test_hook_protections` vaza o `git checkout --detach` da pasta `main`; 8 casos de `test_understood_chains_still_run` rodam em detached HEAD.
4. Média: a rodada 2 manda chamar o `aifw-qa` em classes que não o têm e estende o paralelo a security e tester, fora da spec.
5. Média: `SKILL.md:51` ainda oferece `aifw validate` como verificação sem condição.
6. Média: `aifw-qa.md` diz sem condição que o `validate` registra o próprio resultado e que o adversário já terminou.
7. Baixa: `aifw-adversary.md:44` diz que o `aifw-qa` cobre a suíte.
8. Baixa: `revisao.md:16` sugere a suíte completa local quando algo muda.

Ressalvas: `--level "$LVL"` fora de L0 a L3; níveis repetidos; ADR-0106 não cita o ADR-0089; a tabela do `SKILL.md` descreve só a rodada 1; falta dizer se o QA descartado recebe o brief completo de novo.

Resultado: reprovado
