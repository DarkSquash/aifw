# Design — Ajustes pequenos da auditoria

## Context

`approving` (`specs.py`) só aceita a resposta feita inteira de frases conhecidas (ADR-0074). `assert_approval` só cobra L3 (ADR-0037). `assess_adoption` (`brownfield.py`) devolve `stale` a qualquer fato novo. `store` (`assessment.py`) lê o maior id e grava depois, sem trava entre os dois passos.

Testado numa cópia: com o `discovery.json` da versão aprovada, o digest confere e a adoção sai `stale`; sem o vencimento por fato novo, sai `current`.

## Approach

1. **Aprovação** (`specs.py`): `aprovo`, `aprovado` e `aprovada` aceitam o complemento "o plano", "a mudança" ou "tudo"; `pode` aceita `prosseguir` e `continuar`; 👍, 👌 e ✅ (com ou sem tom de pele) contam como cortesia, que nunca aprova sozinha. A regra da resposta inteira não muda.
2. **Aviso de L2** (`gates.py`, `validate_change_workspace`): sem aprovação válida em L2, um resultado `human-approval` em `audit` entra nos avisos do relatório. Um resultado só por gate.
3. **Adoção** (`brownfield.py`): a conferência do catálogo aprovado vem antes; adoção aprovada com fatos novos sai `current`, com o que entrou e saiu. Adoção não aprovada segue `stale`.
4. **aifw** (`.aifw/adoption/discovery.json`): volta à versão aprovada, tirada do git.
5. **Registros**: evidência de `impasse attempt` e `impasse revalidate` passa por `project_path(..., file=True)` no CLI; `summarize_runs` recusa sessão com nome que não existe; o id do avaliador é calculado e gravado sob a mesma trava do `append_jsonl`.

## Decisions

- ADR-0095 (0094 é da PRAC-56). Emenda ADR-0074, no texto da aprovação.
- L2 sem aprovação só avisa: a trava saiu por decisão da pessoa (ADR-0037).
- A adoção é um retrato aprovado uma vez; vencer a cada ADR pediria uma aprovação no terminal por PR.
- Não toca em `shell.py`, `indirect.py` nem `hooks.py`, que a PRAC-56 vai mudar. Só o `CHANGELOG.md` é comum.

## Risks and rollback

- Mais frases aprovam um plano; o risco fica contido pela regra da resposta inteira e por "?" e ressalvas continuarem derrubando o pedido.
- Uma adoção desatualizada deixa de cobrar nova análise; o `adopt status` continua mostrando a diferença.
- Rollback: reverter o commit do PR. Sem migração de dados.
