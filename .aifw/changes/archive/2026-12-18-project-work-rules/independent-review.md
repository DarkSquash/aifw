# Revisão independente — project-work-rules

Rodada refeita depois da recusa do Merger no PR #52: o registro final anterior (Security, Adversário rodada 3 e QA aprovado com ressalvas) não foi versionado antes do arquivamento e se perdeu; a rodada 1 reprovada está no commit 9237f7a. Os revisores não podem escrever na pasta archive, então devolveram as seções na resposta e o orquestrador as reuniu aqui sem alterar o conteúdo dos achados.

## Security

Modelo: gemini-4-neon-high; conversation_id: 86a5fcfc-fdd6-4665-b6d7-8c8be9dab01a

Escopo revisado: diff completo `project-work-rules` (base 6cd9f6f, com os ajustes pedidos pelo Merger): `schemas/project-manifest.schema.json` (`spec.multica`), `templates/claude/skills/aifw-workflow/SKILL.md`, `templates/claude/projects-instructions.md`, `aifw.yaml`, docs, ADR-0071, specs e testes. Não há código Python de produção novo nem mudança em `python/aifw/hooks.py`, `python/aifw/shell.py` ou `.aifw/permissions.yaml`. Sem dependência nova nem segredo (o `aifw.yaml` traz só ids de agente e nomes de workspace e projeto).

### Achados provados

Nenhum.

### Ressalvas (sem prova de exploração; não reprovam)

1. `spec.multica.workspace` e `spec.multica.project` aceitam metacaracteres de shell (schema linhas 76-77; uso em SKILL.md linha 83). Reproduzido no schema. Não provado como exploração: exige escrever no `aifw.yaml` versionado, arquivo de controle que já tem poder maior (`spec.externalAllowlist`, `spec.review.externalModel`); a skill não prescreve comando com esses campos; o `shell.analyze` do hook enxerga `$(...)`. Endurecimento opcional: `workspace` `^[A-Za-z0-9_.-]+$` e `project` sem aspas, `$`, crase, `;`, `|`, `&`.
2. `spec.multica.cli` aceita caminhos relativos, `..`, `\` e UNC. Campo documentado como comando ou caminho; mesma fronteira de confiança da ressalva 1. `multica; rm` é recusado.
3. Sem `maxLength`; `project` aceita só espaços. Mesma fronteira.
4. O `$` das regex, no `re` do Python, casa antes de um `\n` final. Não reproduzido como payload.
5. O wakeup de conflito vale também para L3 CRITICAL; decisão explícita da spec e do ADR-0071 (o merge continua com a pessoa).
6. Um UUID trocado no `aifw.yaml` redireciona a atribuição; consequência aceita no ADR-0071.

## Adversário

Modelo: gemini-4-neon-high (Neon, via `agy --mode plan`); conversation_id: beced7d7-11d3-418b-b579-191364258867

Escopo revisado: o diff completo (base 6cd9f6f, com os ajustes pedidos pelo Merger), a spec `project-work-rules` e os critérios (Acceptance). Achados das rodadas anteriores (docs condicionadas a `spec.multica`, testes resistentes ao rollback, formato) conferidos como corrigidos.

Achados provados: nenhum. Os 6 pontos do Neon foram reproduzidos com `jsonschema` e leitura do código; nenhum viola a spec nem os critérios, nem quebra comportamento existente.

Conferido: `pytest tests_python/test_project_work_rules.py tests_python/test_graphify_default.py`: 34 passaram; `projects_instructions()` não traz "O merge é sempre do usuário".

### Ressalvas (reproduzidas, sem violar a spec)

1. `cli` recusa caminho com espaço ou não ASCII (ex.: `C:\Program Files\...`). Endurecimento pedido pelo Merger; vale documentar o formato aceito.
2. `project` aceita só espaços; a spec diz "não vazias" e nome com espaço é legítimo.
3. A skill também não atribui ao Merger com `metadata.level: L3` ou dúvida de nível, espelhando `docs/merger.md` passo 3; `projects-instructions.md` e `docs/claude-code.md` dizem só "exceto L3 CRITICAL".
4. UUID obrigatório em `mergerAgentId` e `conflictAgentId`, mais estrito que o texto da spec ("strings não vazias"); os ids reais da Multica são UUID.
5. A linha do `AIFW: ...` no corpo do PR cita o Merger fora da seção da Multica; já existia antes.
6. A skill remete a `docs/merger.md`, que só existe no repo do aifw; já existia antes.

Ressalvas do Neon não verificadas: `approval.record` do `change.yaml` arquivado aponta para `active/` (padrão de todo arquivamento); remover `spec.multica` desliga todo o fluxo da Multica (dito no ADR); `test_projects_text` não confere todas as frases.

## QA

Escopo: diff completo `project-work-rules` (base 6cd9f6f, com os ajustes pedidos pelo Merger no PR #52). Spec: `.aifw/specs/current/project-work-rules.yaml`. Security e Adversário desta rodada sem achado provado.

### Critérios de aceitação

1. `spec.multica` completo valida; chave desconhecida ou id vazio é recusado; sem o bloco continua válido. Coberto por `test_multica_config` e `test_multica_config_rejects` (chave extra, id vazio, id só com espaço, `conflictAgentId` ausente, id não UUID, `cli: "multica; rm"`) e `test_repo_manifest_validates`.
2. A skill instalada traz a seção da Multica e diz que, sem `spec.multica`, ela não se aplica. Coberto por `test_skill_rules` (`spec.multica`, Em andamento, Em revisão, `mergerAgentId`, `conflictAgentId`, wakeup, `spec.locale`, `uv tool install --force .`, push da branch, branch padrão, assinatura, `aifw claude enable`, `metadata.level: L3`).
3. `aifw claude projects` não diz mais que o merge é sempre do usuário e traz o lembrete pós-merge genérico. Coberto por `test_projects_text` e `test_graphify_default.py::test_claude_projects_prints_standard_instructions`.
4. Testes e validate. Suíte completa: 1449 passed. `aifw validate --change project-work-rules` passou antes do arquivamento e não é reproduzível depois dele (mudança arquivada; spec em `specs/current`).

### Recomendações do Merger

1. `cli` fora do `aifw.yaml` e ids fictícios no exemplo de docs: atendida.
2. Precaução de L3 na skill: atendida; `projects-instructions.md` e `docs/claude-code.md` dizem só "exceto L3 CRITICAL" (ressalva menor; a skill é a fonte da regra).
3. Nota de migração no CHANGELOG: atendida.
4. Testes: atendida.
5. Sharp edge do `cli` e dos ids: atendida (UUID nos ids, `pattern` no `cli`).
6. Wakeup: texto diz "branch padrão"; a compatibilidade de `--expires-in` com `--until-pr` não foi confirmada pelo `--help`, mas a combinação já é usada na prática (wakeups criados em PRAC-17 e PRAC-18).

### Documentação e Standards

ADR-0071, `docs/claude-code.md`, `docs/merger.md`, CHANGELOG e spec coerentes. Sem violação de padrão documentado; sem código Python de produção novo; hook e permissões intocados.

### Ressalvas (não reprovam)

- `cli` não aceita caminho com espaço ou não ASCII.
- `project` aceita valor só com espaços.
- `aifw validate --change` não é reproduzível depois do arquivamento.

Resultado: aprovado com ressalvas
