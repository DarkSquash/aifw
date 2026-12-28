# Revisão independente: blueprint-review

## Security

Modelo: gemini-4-neon-high; conversation_id: bccde04c-0a1f-441a-a0ac-e7e6f61493cf

Achados provados: nenhum. O hook e o `permissions.yaml` não estão no diff; os caminhos novos são constantes; não há shell, desserialização, dependência nem segredo novo; as mensagens não reproduzem o conteúdo dos arquivos; as regex novas não têm backtracking catastrófico (100 mil caracteres em 0,018 s); sem ciclo de import.

Ressalvas:

1. `gates.py`, `map_line` e `marked_lines`: com linhas contraditórias ou arquivo malformado (valor entre crases, cerca de crases sem fechamento, cerca `~~~`), o gate pode passar havendo um `desatualizado`. Sozinho, o valor entre crases falha fechado.
2. `intake.py`, `review_gap`: `Digest:` e `Resultado:` não são ligados entre si; resposta anexada em vez de regravada aproveitaria um `aprovado` antigo.
3. `gates.py`, `review_result`: lê `utf-8`, não `utf-8-sig`; com BOM na primeira linha, falha fechado.
4. Apagar ou renomear o mapa desliga a exigência da linha, como diz a spec ("quando existe"); a remoção aparece no diff.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 052a6290-4278-4c26-bf6f-3c913e6b73fb

Achados provados: nenhum. Critérios 1 a 4 se comportam como descritos (56 testes dos dois arquivos e sondas fora do repositório); nenhum texto em vigor achado contra o critério 5.

Ressalvas (severidade baixa):

1. `gates.py`, `marked_lines`: só a cerca de três crases é reconhecida; `Mapa:` dentro de `~~~`, de bloco indentado ou de cerca aninhada conta. A leitura de `Resultado:` já era assim.
2. `intake.py`, `review_gap`: o mesmo ponto 2 do Security; `docs/project-intake.md` dizia "terminar em", e o código não exige que a linha seja a última.
3. `gates.py`, `map_line`: valor entre crases não é reconhecido; `atualizado, falta a tabela` passa.
4. `intake-impasse.md` não pedia a leitura de `revisao.md`, sem a qual o hook nega a primeira delegação ao `aifw-qa`.
5. `review_result` com BOM: o mesmo ponto 3 do Security, anterior à mudança.

Depois desta etapa, só texto mudou: `intake-impasse.md` pede a leitura de `revisao.md` e a regravação do arquivo inteiro (ressalvas 2 e 4), e `docs/project-intake.md` descreve a linha `Resultado:` como o código a lê (ressalva 2).

## QA

Segunda etapa, sobre o diff final com a `main` mesclada (PRAC-68). Este repositório não tem `docs/project-blueprint.md`, então não há linha de mapa.

### Critérios de aceitação

1. Sem a conferência, `NOT_READY`, Charter intacto e motivo: `tests_python/test_intake_blueprint.py::test_approval_needs_the_content_check` (caso "does not exist", compara os bytes do Charter). Coberto.
2. Reprovada, sem linha de resultado, sem digest, digest dentro de cerca, mapa ou Charter alterado são recusados: os outros seis casos do mesmo teste, mais `test_an_unreadable_content_check_is_no_error_in_status`. Aprovado e aprovado com ressalvas passam: `test_a_checked_project_is_approved`. Coberto.
3. Charter já aprovado segue completo sem a conferência: `test_a_project_approved_before_keeps_its_approvals` (nenhum `intake-review.md` é criado) e o fim de `test_a_checked_project_is_approved`. Coberto.
4. Linha do mapa no gate: `tests_python/test_review_verdict.py::test_the_gate_asks_about_the_blueprint`, `test_the_map_line_does_not_replace_the_verdict` e `test_validate_asks_the_map_line_only_with_a_blueprint` (com e sem mapa). Coberto.
5. Textos em vigor: busca abaixo. Coberto.

### Cenários da spec

`SCN-AIFW-INTAKE-REVIEW-REQUIRED`, `SCN-AIFW-INTAKE-REVIEW-APPROVED` e `SCN-AIFW-BLUEPRINT-LINE`: testes acima, marcados com o ID. `SCN-AIFW-INTAKE-BLUEPRINT-APPROVE`, `-LEGACY` e `-STATUS`: `test_approval_needs_the_blueprint`, `test_a_project_approved_before_keeps_its_approvals` e `test_status_names_the_missing_sections`.

### Suíte e gates

`aifw validate --change blueprint-review --json`, uma vez: código 2, `blocked`. Passaram `build`, `cli-docs`, `context-integrity`, `lint`, `manifest`, `project-map`, `secret-scan`, `session-conformance` e `typecheck`; `missingArtifacts` vazio. Bloquearam:

- `independent-review`: esperado, faltava a linha de resultado.
- `tests`: estouro do limite de 600 s (`pytest -q -n auto`), sem veredito e sem nenhum teste apontado como falho.

Como o gate `tests` não cobriu o diff (não terminou), rodei a suíte avulsa uma vez, `python -m pytest -q -n 4`: `3298 passed in 745.18s`, código 0. Sem falha, o estouro é carga da máquina. `git status` limpo depois.

### Textos em vigor

Termos procurados (fora de `changes/archive/`): "julg", "nenhum modelo", "avalia as respostas", "não é julgado/conferido", "nada impõe/cobra", `intake approve`, "mapa preenchido", "aprovação do Charter/intake", `project-blueprint`, "blueprint", "mapa do projeto", ADR-0076, ADR-0091, `independent-review`, `Resultado:`, `aifw-qa`, "revisor único", `intake`, `nextAction`.

Achado: nenhum trecho em vigor tornado falso. `docs/project-intake.md`, `README.md`, `HOW_TO_USE.md`, `docs/cli.md`, `docs/quality-gates.md`, `docs/architecture.md`, `docs/claude-code.md`, adoção, referências da skill e `aifw-qa.md` trazem a regra nova; ADR-0076 e ADR-0091 apontam o ADR-0101; `cli-reference.generated.md` passa no `cli-docs`; CHANGELOG com "Atenção ao atualizar" e `docs/migrations.md` atualizados. `.aifw/specs/current/` fica para o archive. As cópias em `.claude/` são geradas e ignoradas pelo git.

### Standards

Nenhuma violação de padrão documentado (`AGENTS.md`, gates `lint` e `typecheck`). Smells, só juízo:

- `gates.py`, `map_line`: repete o formato de `review_verdict` (coletar valores, o negativo vence, senão o último). Possível Duplicated Code, pequeno; `marked_lines` já extrai a parte comum.
- `intake.py` importa `APPROVED`, `marked_lines` e `review_verdict` de `gates.py`: a leitura de parecer passou a ter dois clientes e mora no módulo dos gates. Aceitável.

### Ressalvas

1. O `validate` ainda não saiu verde: antes do `ready` e do archive é preciso um `validate --change --write` em que o gate `tests` termine dentro dos 600 s.
2. `templates/claude/skills/aifw-workflow/references/revisao.md:14` diz que os revisores recebem só o diff, a spec e os critérios; a conferência do intake, que manda ler esse arquivo, não tem diff e leva o `reviewDigest`. A exceção está escrita em `intake-impasse.md` e em `aifw-qa.md`; o trecho trata da revisão de mudança.
3. As tabelas de papéis (`docs/claude-code.md:202`, `SKILL.md:81`) não citam a conferência do intake: incompletas, não falsas.
4. `HOW_TO_USE.md`, "Comandos típicos": vai de `template copy` a `intake approve` sem lembrar a conferência; a lista numerada acima dela e a seção do comando a citam.
5. Valem as ressalvas de Security e Adversário sobre a leitura de linhas malformadas; nenhuma contraria a spec.

Resultado: aprovado com ressalvas
