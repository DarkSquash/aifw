# Revisão independente — skill-gate

Modelo externo dos revisores Security e Adversário: gemini-4-neon-high (Antigravity CLI). Rodadas anteriores em `evidence/independent-review-1.md` a `-4.md`.

## Security

Aprovado na rodada 2 (conversa 2bc0d61f-dd0f-4c4d-b1f9-e8de7d2564ed): S1 e as ressalvas da rodada 1 fechados, nenhum achado provado.

Ressalvas de borda, aceitas: relógio atrasado adia a liberação da terceira tentativa; se apagar o temporário também falhar, a exceção escapa; um hook do usuário que comece por `aifw-skills ` é tratado como do AIFW.

## Adversário

Rodada 4 (conversa c8d1fecf-9395-40d3-b7be-75d7e007ff9a), sobre `evidence/round4.diff`: nenhum achado provado. O achado da rodada 3 foi fechado, e a comparação com as versões anteriores, em 65 formas de cada comando, não mostrou perda de cobrança.

Ressalvas:

1. Os ramos novos da regra de texto não tinham teste próprio: dois casos acrescentados depois desta rodada.
2. Caminho entre aspas numa linha que o leitor não entende não é cobrado, como antes.
3. `$r += gh pr create`, `[string]$u = gh pr create` e `return gh pr create` não são cobrados no PowerShell, como antes.

## QA

Rodada seguinte à reprovação (`evidence/independent-review-4.md`), sobre `evidence/round5.diff`, o merge `af64022` (PR 90) e o commit `4b74384`.

### Achado anterior

Fechado. O status do `docs/decisions/ADR-0016-per-project-activation.md` (linha 3) marca a emenda do ADR-0100 nos três pontos apontados (instalação só do `/aifw`, hook global, projetos sem AIFW sem hook), e o `ADR-0100-skill-gate.md` (linha 7) traz `Amends: ADR-0016 ... e ADR-0013`. O texto novo confere com `python/aifw/claude.py` (`register_skill_gate`) e `docs/claude-code.md` linha 3.

### Ressalvas anteriores

| # | Ressalva | Situação |
| --- | --- | --- |
| 1 | Hook não testado numa sessão real do Claude Code | continua, para depois do merge |
| 2 | Latência não medida | fechada: `design.md`, "Risks and rollback" (cerca de 0,4 s por edição sem pacote; número registrado, não remedido pelo QA) |
| 3 | Aviso de tabela inválida sem teste | fechada: `test_invalid_table_is_announced_at_session_start` |
| 4 | `grill-me` no ADR-0013 | fechada: anotado no status, linha 3 |
| 5 | `evidence/tests.txt` antigo | fechada: arquivo removido, sem referência fora do histórico |

### Critérios de aceitação

A correção não mudou código. A tabela da rodada anterior continua valendo (`independent-review-4.md`, critérios 1 a 6 e cenários FILE, COMMAND, BRIEF, OPEN, INSTALL e OFF, todos cobertos em `tests_python/test_skill_gate.py`); o critério 5 agora tem também o teste do aviso de tabela inválida.

`uv run --no-sync pytest -q -n 4 -p no:cacheprovider tests_python/test_skill_gate.py`: 75 passaram.

### Merge da main (PR 90)

Comparadas as linhas de cada lado com o resultado do merge: em `python/aifw/claude.py` só difere o bloco de import de `.common`, que une os dois lados (mais `tempfile` e `.skill_gate`); em `HOW_TO_USE.md` a frase sobre `aifw claude install`, que a `main` mudou de seção, ficou com o texto desta mudança. `README.md`, `docs/claude-code.md`, `docs/cli.md`, `CHANGELOG.md` e `common.py` mantêm os dois lados. Não há marcador de conflito nem número de ADR repetido.

### Textos em vigor

Procurados de novo, fora de `changes/`, já com o que veio da `main`: `claude install`, "hook global", "instala só", "não carregam", "nem hook", `grill-me`, "hook de usuário", "escopo do usuário", `ADR-0016`, `ADR-0013`. Nenhum texto em vigor falso: o que resta nos ADR-0016 e ADR-0013 está coberto pela anotação no status; `.aifw/specs/current/aifw-control-plane.yaml` linha 80 e `README.md` continuam verdadeiros; o CHANGELOG traz a entrada com "Atenção ao atualizar".

### Validação e gates

`aifw validate` e a suíte inteira não foram rodados nesta rodada, a pedido da sessão principal (PC em fila): ela roda o `validate` logo depois, com este arquivo final. O `evidence/validation.json` é de antes da correção e do merge e só vale depois dessa execução; a aprovação abaixo não atesta a suíte sobre o estado atual.

`Mapa:` não se aplica (não há `docs/project-blueprint.md`). Standards: a correção só tem texto de ADR e um teste, sem violação; os juízos da rodada anterior continuam.

Resultado: aprovado com ressalvas
