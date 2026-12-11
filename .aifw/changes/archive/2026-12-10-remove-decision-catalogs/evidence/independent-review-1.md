## Adversário

Escopo: `git diff HEAD` mais os arquivos não rastreados (`test_assessment_legacy_decisions.py`, ADR-0060, pasta da mudança), contra a spec `specs/task-assessor.delta.yaml` (REQ/SCN-ASSESSOR-LEGACY-DECISIONS), a seção Acceptance de `proposal.md` e o ADR-0060. Conferi quem chama o que saiu (`catalogs`, `suggest_signals`, `run_decisions`, `driver_question`, `SIGNAL_CONFIDENCE`, `UNKNOWN_SIGNAL`, `LOGS["decisions"]`, `APPROVALS`), o caminho do manifesto legado (`settings`, `enabled`, `blocker`, `pending_notices`, `report`, `record_verdicts`, `evaluate`), os schemas que sobraram (nenhum `$ref` para os quatro removidos), o empacotamento (`setup.py`, `MANIFEST.in`, `verify_wheel.py`), as cópias em `.claude/` e a documentação.

Verificado sem falha (com `PYTHONPATH=<worktree>/python`):

- Suíte completa: `3016 passed`.
- `ruff check`: limpo. A referência da CLI gerada em memória (`render()`) é igual a `docs/cli-reference.generated.md`. `map check`, `resolve check` e `claude check` passam.
- `aifw --help` não cita `decision` nem `principle`. `aifw decision list` e `aifw principle list` caem em `invalid choice`.
- `assess eval`, `assess report` e `assess verdict` com `--feature decisions` recusam por `choices=FEATURES`. `pending_notices` só percorre `FEATURES`, então um `decisions.jsonl` com 60 linhas não gera lembrete (coberto por `test_reminders_never_mention_decisions`).
- Os casos de `context-cases.yaml` que sobraram apontam só para arquivos existentes.

### Achado 1: `docs/routing.md:48` ainda anuncia a avaliação `decisions` (severidade baixa)

- Spec: `task-assessor.delta.yaml:11` ("a entrada não deve ligar nenhuma avaliação nem lembrete; os comandos assess [...] devem recusar decisions"). `proposal.md:13` põe a documentação no escopo, e o ADR-0060, item 2, tira `decisions` de `FEATURES`.
- O texto atual da linha é: "Os outros recursos (`impasse`, `context`, `intake`, `traceability`, `decisions`) continuam em modo sombra: só registram."
- Cenário: quem lê `docs/routing.md` entende que `decisions` ainda é um recurso em modo sombra que grava registros. Na prática a entrada é ignorada, e `aifw assess report --feature decisions` responde `MANIFEST_INVALID: argument --feature: invalid choice: 'decisions' (choose from 'tasks', 'impasse', 'context', 'intake', 'traceability')`. A mudança corrigiu a mesma lista em `HOW_TO_USE.md`, mas não aqui.
- Evidência: `grep -n "decisions" docs/routing.md` aponta a linha 48, e o comando acima foi rodado.
- Correção: tirar `decisions` da lista.

### Achado 2: o catálogo de decisão do profile Flutter continua no pacote, sem leitor e sem schema (severidade baixa)

- Arquivo: `profiles/flutter-mobile/decisions/state-management.yaml` (`kind: DecisionCatalog`).
- Ligação com a mudança: o único leitor era `catalogs.load_decision_catalogs` (`git show HEAD:python/aifw/catalogs.py`, linhas 31 e 32: `assets() / "profiles" / slug(profile) / "decisions"`), que foi apagado junto com `schemas/decision-catalog.schema.json`, o schema que validava o arquivo. O ADR-0060 remove o conceito inteiro de catálogo de decisão (itens 1 e 2), e o profile é conteúdo do próprio AIFW, não um profile de projeto.
- Cenário: o wheel continua levando o arquivo, por `recursive-include profiles *` (`MANIFEST.in:4`) e por `"profiles"` em `ASSET_DIRS` (`setup.py:12`). É um `DecisionCatalog` que nenhum código lê e que não valida contra nenhum schema existente. O passo 5 de `docs/migrations.md` ("Um profile com `decisions/` próprio fica sem leitor") vale para profiles de terceiros. Aqui o próprio framework entrega o caso.
- Evidência: `ls profiles/flutter-mobile/decisions` lista `state-management.yaml`. `grep -rn "DecisionCatalog\|decision-catalog" python schemas` não encontra nada.
- Correção: apagar `profiles/flutter-mobile/decisions/`, ou registrar no ADR-0060 por que ela fica.

### Ressalvas (não reprovam)

- Não rodei build, `verify_wheel.py` nem um projeto de teste pela CLI, porque o hook nega ao revisor comandos que gravam arquivos, mesmo fora do projeto. O cenário legado (validação, `settings`, lembretes, `SessionStart`, recusa no parser) está coberto pelos três testes de `test_assessment_legacy_decisions.py`, que passaram.
- O ADR-0013 (itens 3 e 4 e a consequência da linha 28) ainda diz que `principle-catalogs/` e `aifw principle list` permanecem, sem link para o ADR-0060. O ADR-0060 declara "Amends: ADR-0013", e o repositório nem sempre anota o ADR alterado, então registro só como ressalva.
- O ADR-0004, item 3, ainda fala em oferecer alternativas Flutter "ao motor global de decisões". É histórico e está fora do critério de referências.

Resultado: reprovado
