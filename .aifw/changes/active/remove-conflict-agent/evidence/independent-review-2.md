## Adversário

Modelo: claude-sonnet-5-6 (só o invólucro, sem chamada ao Neon); conversation_id: não se aplica

Rodada 2. A rodada 1, com a seção Security (sem achado) e a seção Adversário (um achado provado), está em [evidence/independent-review-1.md](evidence/independent-review-1.md).

### Escopo

A correção do achado 1 da rodada 1: a quebra da linha da chamada `read_text` em `tests_python/test_project_work_rules.py`.

### Achados

Nenhum. O achado 1 da rodada 1 está corrigido.

### Evidência

- `uv run --locked --python 3.14 --extra dev ruff format --check python tests_python scripts setup.py`, com ruff 0.16.6 (o do `uv.lock`): `98 files already formatted`, saída 0. O ambiente virtual ficou fora do projeto (`UV_PROJECT_ENVIRONMENT`).
- `ruff check` nos mesmos caminhos: `All checks passed!`, saída 0.
- `python -m pytest tests_python/test_project_work_rules.py tests_python/test_cascade_new_roles.py`: 91 passaram. A suíte completa não foi rodada aqui.
- A asserção corrigida é a mesma; o diff contra o `HEAD` não mostra mais mudança nessas três linhas.

### Ressalvas (não reprovam)

- O gate `lint` do `.aifw/gates.yaml` roda só `ruff check`; falha de formato só aparece no CI. É anterior a esta mudança e fora do escopo dela.
- As ressalvas da rodada 1 sobre `docs/merger.md` (passo 6), `projects-instructions.md` e o `purpose` da spec continuam valendo.

## QA

Eixo Standards e conferência de entrega. O eixo Spec foi do adversário.

### Gates

- `uv run --python 3.14 --extra dev aifw validate --change remove-conflict-agent --write --json`, uma vez: passaram `build`, `cli-docs`, `context-integrity`, `lint`, `manifest`, `project-map`, `secret-scan`, `session-conformance`, `tests` e `typecheck`. Único bloqueio: `independent-review`, porque este arquivo ainda não tinha a linha de resultado; o comando saiu com 2. O `evidence/validation.json` gravado reflete esse estado bloqueado.
- Passos do `ci.yml` fora do validate: `ruff format --check python tests_python scripts setup.py` deu `98 files already formatted`; `generate_cli_reference.py --check` é o gate `cli-docs`, que passou em 3.14.
- Não rodados: a suíte em Python 3.11 (o do CI; aqui foi 3.14) e `scripts/verify_wheel.py`.

### Critérios da proposta e cenários do delta

| Item | Evidência |
|------|-----------|
| Nenhum texto em vigor manda criar o wakeup nem cita o agente como quem resolve | Skill instalada, `aifw claude projects` e `docs/merger.md`: `tests_python/test_project_work_rules.py::test_only_the_session_resolves_conflicts`. No CHANGELOG não lançado o critério não se cumpre (achado 1). |
| `spec.multica` sem e com `conflictAgentId` valida; chave desconhecida é recusada (SCN-WORK-MULTICA-CONFIG) | `test_multica_config` e `test_multica_config_rejects` |
| Merger com PR em conflito aguarda, com a issue dele, e manda reabrir a conversa encerrada | `docs/merger.md`, linha 22; o teste confere "Se ela foi encerrada, reabra-a" |
| Devolução ao Merger por tirar e pôr a atribuição (SCN-WORK-RETURN-CONFLICT) | `test_only_the_session_resolves_conflicts` (ordem `--unassign`, depois `--to-id`) |
| SCN-WORK-RETURN-USER | o mesmo teste ("não mude a atribuição por causa do conflito") |
| SCN-WORK-RETURN-REFUSAL | `test_skill_returns_refused_pr_to_merger` |
| SCN-WORK-SKILL-RULES | `test_skill_rules` e o laço de termos ausentes do teste de conflito |
| ADR, CHANGELOG com "Atenção ao atualizar" | `docs/decisions/ADR-0098-remove-conflict-agent.md`; `CHANGELOG.md`, linha 15 |

### Textos em vigor

Termos procurados no projeto: `Craude`, `conflictAgentId`, `conflict agent`, "agente de conflitos", o id do agente, `until-pr`, `wakeup`, "rechecagem", "reserva", "conflito", "resolve".

**Achado 1 (reprova).** Entradas ainda não lançadas do `CHANGELOG.md` ficaram falsas. A seção `## Não lançado` sairá junta numa versão.

- Linha 10: diz que a skill e as instruções do Claude Projects trazem o "wakeup de conflito". O diff tirou o wakeup das duas.
- Linha 27: diz que o agente de conflitos vira reserva e manda regravar as instruções dele com a "rechecagem em `docs/merger.md`". A seção foi apagada, e a linha 15 manda arquivar o agente.
- Linha 29: cita a "nova seção com o passo 8 do Craude" em `docs/merger.md` e manda regravar esse passo. A seção foi apagada.
- Linha 97: diz que `docs/merger.md` manda o Craude, na reserva, resolver e devolver a issue. O arquivo não diz mais isso.

Precedente no repositório: o PR #73 (commit `020eb48`, ADR-0087) reescreveu entradas não lançadas que a regra nova tinha tornado falsas. O não objetivo da proposta ("Alterar ADRs e entradas antigas do CHANGELOG") prevê deixar como está; a regra deste revisor trata entrada não lançada como texto em vigor. Corrigir as quatro linhas contraria esse não objetivo, e a decisão de mudá-lo é do agente principal com a pessoa.

Sem defeito no restante: `.aifw/specs/current/project-work-rules.yaml` ainda cita o agente nos requisitos, que o delta altera no archive; o `purpose` já está certo; `cascade-roles.yaml`, README, `docs/`, templates e código não têm outro trecho falso. ADR-0069, 0071, 0085 e 0087 estão declarados como revistos em parte no ADR-0098.

### Standards

Fontes: `AGENTS.md`, `CONSTITUTION.md`, `pyproject.toml` (ruff), convenção dos ADRs e a lista de smells da skill `code-review`. Não há `CONTRIBUTING.md` nem `CODING_STANDARDS.md`. Nenhuma violação dura no código, no schema ou nos testes; nenhum smell a registrar.

### Ressalvas (não reprovam)

- A linha `Status` dos ADR-0069, 0071, 0085 e 0087 não aponta para o ADR-0098. Os três primeiros apontam para o ADR-0087 nesse mesmo assunto, e os PRs #73 e do ADR-0096 acrescentaram a remissão. É convenção praticada, não escrita.
- `docs/decisions/ADR-0064-remove-resolve-conflicts.md`, contexto, e `CHANGELOG.md`, linha 107, dizem que a resolução de conflitos passou para um agente externo. Leio como registro do motivo da época; a decisão do ADR-0064 continua valendo.
- Os passos de depois do merge (arquivar o Craude, regravar o Merger, tirar o wakeup do `~/.claude/CLAUDE.md`, memória) estão na proposta e não no `tasks.yaml`. Até lá, as instruções vivas fora do repositório seguem as antigas.

Resultado: reprovado
