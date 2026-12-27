## Rodadas anteriores

- Rodada 1: seções Security (sem achado) e Adversário (um achado, de formato), em [evidence/independent-review-1.md](evidence/independent-review-1.md).
- Rodada 2: Adversário (achado da rodada 1 corrigido, nenhum novo) e QA (um achado, entradas não lançadas do CHANGELOG), em [evidence/independent-review-2.md](evidence/independent-review-2.md).

## QA

Rodada 3: conferência da correção do achado do QA. Desde a rodada 2 mudaram o `CHANGELOG.md`, a linha `Status` dos ADR-0069, 0071, 0085 e 0087 e o não objetivo em `proposal.md`.

### Achado da rodada 2

Corrigido nas quatro entradas de `CHANGELOG.md`:

- Linha 10: o "wakeup de conflito" saiu da lista de regras.
- Linha 27: saíram o agente como reserva, a rechecagem e a instrução de regravar o agente de conflitos; ficam a conversa do PR e os passos 4 e 6 do Merger.
- Linha 29: quem resolve e devolve é a conversa do PR; saíram o passo 8 do Craude e a instrução de regravá-lo.
- Linha 97: saiu "ou o Craude na reserva".

No CHANGELOG não lançado, o agente só é citado na linha 15, a entrada que o retira. Nova busca no projeto por `Craude`, `conflictAgentId`, "agente de conflitos", o id do agente, `until-pr`, "wakeup de conflito" e "rechecagem": sobram ADRs revistos pelo ADR-0098, o próprio ADR-0098, o texto de compatibilidade (schema, `docs/claude-code.md`, teste) e `.aifw/specs/current/project-work-rules.yaml`, que o delta altera no archive.

As linhas `Status` dos quatro ADRs apontam para o ADR-0098; a decisão deles não foi reescrita. A ressalva da rodada 2 sobre isso está fechada.

### Critérios da proposta e cenários do delta

| Item | Evidência |
|------|-----------|
| Nenhum texto em vigor manda criar o wakeup nem cita o agente como quem resolve | `tests_python/test_project_work_rules.py::test_only_the_session_resolves_conflicts` (skill instalada, `aifw claude projects`, `docs/merger.md`) e a busca acima, para o CHANGELOG |
| `spec.multica` sem e com `conflictAgentId` valida; chave desconhecida é recusada (SCN-WORK-MULTICA-CONFIG) | `test_multica_config` e `test_multica_config_rejects` |
| Merger com PR em conflito aguarda, com a issue dele, e manda reabrir a conversa encerrada | `docs/merger.md`, linha 22; o teste confere "Se ela foi encerrada, reabra-a" |
| Devolução ao Merger por tirar e pôr a atribuição (SCN-WORK-RETURN-CONFLICT e SCN-WORK-RETURN-USER) | `test_only_the_session_resolves_conflicts` |
| SCN-WORK-RETURN-REFUSAL | `test_skill_returns_refused_pr_to_merger` |
| SCN-WORK-SKILL-RULES | `test_skill_rules` e o teste de conflito |
| ADR e CHANGELOG com "Atenção ao atualizar" | `docs/decisions/ADR-0098-remove-conflict-agent.md`; `CHANGELOG.md`, linha 15 |

### Standards

Igual à rodada 2: nenhuma violação dura nem smell. O código, o schema e os testes não mudaram desde então.

### Gates

O `aifw validate` desta rodada roda depois de gravado este arquivo, com o código do repositório; o resultado fica em [evidence/validation.json](evidence/validation.json). Na rodada 2 passaram todos os gates, menos `independent-review` (faltava a linha de resultado), e `ruff format --check` passou.

### Ressalvas (não reprovam)

- O não objetivo da proposta foi ajustado depois da aprovação registrada em `approval.md`, para permitir esta correção. O texto diz que foi ajustado; não há registro de que a pessoa tenha visto o ajuste, e vale avisá-la.
- `docs/decisions/ADR-0064-remove-resolve-conflicts.md`, contexto, e `CHANGELOG.md`, linha 107, falam em agente externo. Registro do motivo da época; a decisão do ADR-0064 continua valendo.
- Os passos de depois do merge (arquivar o Craude, regravar o Merger, tirar o wakeup do `~/.claude/CLAUDE.md`, memória) estão na proposta e não no `tasks.yaml`. Até lá, as instruções vivas fora do repositório seguem as antigas.
- Não rodados: a suíte em Python 3.11 (o do CI) e `scripts/verify_wheel.py`.

Resultado: aprovado com ressalvas
