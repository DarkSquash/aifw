# Revisão independente — intake-documents

Rodadas anteriores: `evidence/independent-review-1.md` e `evidence/independent-review-2.md` (security sem achado; adversário sem achado provado na rodada 2; o QA reprovou na rodada 2).

## QA

Rodada 3, sobre `3400d5a` (merge da `main` em `e92f5fa` e correções): só os quatro achados, a ressalva do teste e o que o merge e as correções poderiam quebrar.

**Achados da rodada 2**

1. **Número de ADR repetido: corrigido.** O ADR é `docs/decisions/ADR-0088-intake-documents.md`; CHANGELOG, `docs/migrations.md`, os status dos ADR, `design.md`, `tasks.yaml`, `traceability.yaml` e o delta citam 0088. `git grep ADR-0087` fora de `evidence/` só acha a decisão da `main` (PRAC-52).
2. **CHANGELOG com textos do avaliador: corrigido.** Saíram "`criticalDemoted` fica", a nota de `assess verdict --value` e `--feature`, e as duas outras menções a `assess verdict` em entradas não lançadas.
3. **ADR-0031: corrigido.** Status anotado e o ADR entrou no "Revê" do ADR-0088.
4. **`README.md:121`: corrigido.** A linha de `templates/` não cita mais spec nem plano e bate com o conteúdo da pasta.

**Ressalva do teste: resolvida.** `test_intake_asks_for_documents_with_the_files_found` grava uma lista não vazia por `set_charter_field` e confere o Charter gravado. `HOW_TO_USE.md` ("Você decide") passou a citar os documentos.

**Correção nova em `intake.py`.** `documents[].path` é gravado com `/`: `require_relative` recusa absoluto, unidade e UNC depois da conversão, `project_path` confere o resultado, e o teste prova `contracts\openapi.yaml` gravado como `contracts/openapi.yaml`. Responde à ressalva do adversário sobre caminho com `\`.

**Merge da `main`.** Os arquivos que o merge trouxe são os mesmos da `main`; o `CHANGELOG.md` manteve as entradas dos dois lados; sem marcadores de conflito.

**Executado nesta rodada**

- `pytest -q` em `test_intake_documents.py`, `test_project_work_rules.py` e `test_audit_features.py`: 46 passaram.
- `ruff check python tests_python scripts`: sem achados. `ruff format --check`: 91 arquivos já formatados.
- Suíte e `validate` não rodados, a pedido: o agente principal roda `validate --change --write` depois desta linha de resultado. Os gates só contam com essa execução.

**Ressalvas** (não reprovam)

- Entradas não lançadas do CHANGELOG (linhas 118 e 126, e a que cita `assessment.FEATURES`) e as notas sequenciais de `docs/migrations.md` sobre `assess report|verdict --feature` narram mudanças anteriores; as entradas desta mudança dizem que os comandos saem.
- POSIX não executado.

Resultado: aprovado com ressalvas
