# Revisão independente — Ajustes pequenos da auditoria

Rodada 2. A rodada 1 está em `evidence/independent-review-1.md`: segurança e adversário sem defeito provado; o QA reprovou por dois textos que a mudança tornou falsos (ADR-0075 e CHANGELOG). Esta rodada confere só a correção.

## QA

Diff conferido: `6efadc0..3f05eef`.

| Item da rodada 1 | Evidência | Situação |
|---|---|---|
| ADR-0075 sem emenda | `docs/decisions/ADR-0075-audit-cli-specs-adoption.md` ganhou a linha "Emenda" sobre o `adopt status` da adoção aprovada; o cabeçalho do ADR-0095 cita o ADR-0075 | corrigido |
| `CHANGELOG.md` falso para adoção aprovada | a entrada do ADR-0075 diz agora "antes da aprovação"; a entrada nova diz "emenda o ADR-0074 e o ADR-0075" | corrigido |
| `traceability.yaml` apontava teste que não cobre o cenário | `SCN-AUTONOMY-APPROVAL-TERMINAL` e `-WHOLE-REPLY` apontam `TEST-CHAT-APPROVAL`; `SCN-AIFW-ADOPT-STALE` aponta `TEST-ADOPTION` | corrigido |
| Import só para testes em `assessment.py` | removido; os três arquivos de teste usam `common.read_jsonl`; nenhuma referência a `read_lines` resta em `python`, `tests_python`, `scripts`, `docs` e `templates` | corrigido |

Verificação desta rodada: `pytest` nos seis arquivos afetados (133 passaram) e `ruff check python tests_python` limpo. A suíte inteira e o `validate` não foram rodados nesta rodada, por instrução da sessão, que roda o `validate --write` no fechamento; a rodada 1 passou em todos os gates com comando sobre `6efadc0`.

Sem ressalvas novas.

Resultado: aprovado
