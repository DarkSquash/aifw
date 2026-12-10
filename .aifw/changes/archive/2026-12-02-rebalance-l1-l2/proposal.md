# Proposal — Haiku no L1 SAFE e Sonnet direto no L2 FAST e L2 SAFE

## Intent

A pessoa quer o Haiku também no L1 SAFE e o Opus fora do L2 de risco baixo e médio: o Sonnet faz a tarefa inteira, sem etapa de planejamento, e só o L2 SAFE mantém o `aifw-qa`.

## Scope

Cascata depois da mudança (o resto fica igual):

| Classe | Planeja | Executa | Revisa |
| --- | --- | --- | --- |
| L1 FAST | ninguém | `aifw-quick` (Haiku) | testes e gates |
| L1 SAFE | ninguém | `aifw-quick` (Haiku), antes `aifw-executor` | testes e gates |
| L1 CRITICAL | ninguém | `aifw-executor` (Sonnet) | testes e gates |
| L2 FAST | ninguém, antes Opus | `aifw-executor` (Sonnet), antes `aifw-quick` | testes e gates, antes `aifw-qa` |
| L2 SAFE | ninguém, antes Opus | `aifw-executor` (Sonnet), a tarefa inteira | `aifw-qa` |
| L2 CRITICAL | Opus | `aifw-executor` | `aifw-adversary`, depois `aifw-qa` |
| L3 FAST | Opus | `aifw-executor` | `aifw-qa` |
| L3 SAFE | Opus | `aifw-executor` | `aifw-adversary`, depois `aifw-qa` |
| L3 CRITICAL | Opus | `aifw-executor` com `model: opus` | `aifw-adversary`, depois `aifw-qa` |

Pontos tocados: regras do avaliador (`assessment.py`), piso da delegação (`required_rank` em `hooks.py`), descrições do `aifw-quick` e do `aifw-executor`, a skill `aifw-workflow`, `docs/routing.md`, `docs/claude-code.md`, README, ADR-0055, specs e testes.

## Non-goals

- Mudar L1 CRITICAL, L2 CRITICAL ou L3.
- Recriar um subagente planejador.
- Mudar a governança CRITICAL (plano aprovado, spec, ADR).

## Acceptance

- O contexto do avaliador e a skill descrevem a tabela acima.
- O hook aceita `aifw-quick` em L1 FAST e L1 SAFE e o nega em L2 FAST e L2 SAFE; `aifw-executor` passa em todos eles.
- Testes e gates passam; skill e subagentes em `.claude/` batem com o template (`aifw claude check`).
