# Revisão independente

As rodadas 1 a 3 estão em `evidence/independent-review-1.md`, `-2.md` e `-3.md`. A rodada 4 foi autorizada pela pessoa no chat depois da terceira reprovação.

## Security

Rodada 1. Modelo: gemini-4-neon-high; conversation_id: 850a7e0c-76f1-49d3-a3c5-9ba67af18d91. Nenhum achado provado; ressalvas em `evidence/independent-review-1.md`.

## Adversário

Rodada 4. Modelo: Claude (fallback; o Gemini ficou sem saída até o `timeout 300` em duas tentativas na rodada 1). Commit revisado antes do rebase: 9678857; `hook_session.py` e `shell.py` chegaram iguais depois dele.

O achado 1 e a ressalva da crase da rodada 3 foram corrigidos; nenhuma regressão encontrada. Nenhum achado provado.

Ressalvas: o comentário de `tests_python/test_hook_references.py:172` ainda descrevia a regra antiga; continuação de linha no meio do próprio passo em texto ilegível passa sem leitura (já passava antes, forma improvável).

## QA

Perfil de revisão: completo. Eixo Standards feito aqui, sem subagente; o adversário já fez o eixo Spec.

Critérios de aceitação de `proposal.md`:

1. `SKILL.md` do template com no máximo 12.000 caracteres e os quatro arquivos com o passo de cada um: atendido. O template tem 11.676 caracteres (11.943 bytes, medidos com `python -I`); `tests_python/test_skill_references.py::test_skill_is_short_and_names_the_four_files` exige 11.700 no template e 12.000 na cópia instalada, as nove linhas da cascata, os quatro nomes de arquivo e as frases-chave. A seção "Arquivos de apoio" do `SKILL.md` lista os quatro arquivos e o passo de cada um.
2. Cada regra do `SKILL.md` anterior está no novo ou num arquivo de apoio: atendido por amostra. Conferi o `SKILL.md` anterior (idêntico ao de `1ecf96f`) contra os cinco arquivos novos: Entrada e escopo, lista de aprovação, Regras de trabalho, tabelas da cascata, Multica (`references/multica.md`), Fechamento, Impasse (`SKILL.md` 1.º item, resto em `references/intake-impasse.md`), Limites da integração, etapas e rodadas da revisão (`references/revisao.md`), classificação e `tasks.yaml` (`references/mudancas.md`). Os cortes que encontrei são os declarados em `evidence/rule-map.md` e são repetição (frase de abertura que repete o `description`, "(Haiku)"/"(Sonnet)", "subir de modelo" repetido, quem revisa em cada classe, que a tabela já diz); nenhuma regra perdida.
3. Hook nega revisor, `aifw spec new|request-approval|archive`, `gh pr create` (só com `spec.multica`) e `aifw impasse open` sem a leitura, com o arquivo no motivo, e libera depois; a leitura vale só para quem a fez: atendido. Código em `python/aifw/hook_session.py` (`reference_steps`, `note_reference`, `unread_reference`) e `python/aifw/hooks.py` (a regra entra depois de `delegation_gap`); testes em `tests_python/test_hook_references.py` (`test_step_is_denied_until_the_file_is_read_whole`, `test_read_by_another_agent_does_not_release_the_step`, `test_pr_create_needs_nothing_without_spec_multica`, `test_quoted_commands_are_not_denied`, `test_other_forms_of_the_step_are_denied`, `test_subagent_reads_for_itself_even_if_the_session_read`).
4. `SessionStart` com `compact` ou `clear` volta a negar, `resume` não: atendido. `session_start` grava o `source` e `unread_reference` só olha as entradas depois do último `compact` ou `clear`; `test_session_start_source_decides_if_the_read_survives` cobre os três casos.
5. `aifw claude enable` instala os quatro arquivos, `check` acusa o ausente e o diferente, `disable` apaga os intactos e mantém os editados: atendido. `python/aifw/claude.py` (`SKILL_FILES` em `enable_project`, `check_project`, `disable_project`); `tests_python/test_skill_references.py` (`test_enable_installs_the_five_files_and_check_reports_the_gaps`, `test_check_flags_a_reference_from_another_version`, `test_disable_removes_untouched_files_and_folders_and_keeps_an_edited_one`, `test_the_installer_lists_exactly_the_template_files`).

Cenários das specs: `SCN-HOOK-REFERENCE-READ`, `SCN-HOOK-REFERENCE-COMPACT` e `SCN-HOOK-REFERENCE-SUBAGENT` ligados a `TEST-HOOK-REFERENCES`; `SCN-SUBAGENTS-SKILL-SIZE` e `SCN-SUBAGENTS-SKILL-INSTALL` a `TEST-SKILL-REFERENCES` e ao rule-map, em `traceability.yaml`, com todos os caminhos existentes.

Documentação contra o código: ADR-0079 (11.700 no template, índice, trava por agente, `SessionStart` com `source`, arquivo ausente manda `aifw claude enable`, limites e reversão), `docs/claude-code.md` (cinco arquivos, `referenceBackups`, `disable` apaga a pasta `references/` vazia, lista dos comandos lidos pelo leitor de shell, só com `spec.multica`), `docs/migrations.md` (passos de atualização) e `CHANGELOG.md` (entrada com a atenção ao atualizar) batem com `claude.py`, `hook_session.py` e `shell.py`. `docs/decisions/` não tem índice a atualizar; as referências antigas à skill (`HOW_TO_USE.md`, `docs/routing.md`, `docs/merger.md`, specs em `.aifw/specs/current/`) seguem verdadeiras com a skill dividida.

Standards (padrões do repositório e lista de smells do `code-review`): o código novo segue o estilo do módulo (docstrings que dizem o porquê, `shell.py` reaproveitado em vez de regex própria, a nota de leitura que nunca muda a decisão). Sem smell que mereça reprovação. A tabela `UNREADABLE_STEPS` repete três comandos que `reference_steps` também conhece; é duplicação pequena, com o motivo no comentário.

Ressalvas (sem prova de falha, não reabrem rodada):

- `evidence/rule-map.md` diz, no alto, que o texto antigo sai de `git show HEAD:templates/claude/skills/aifw-workflow/SKILL.md`; com o commit feito, `HEAD` já é o `SKILL.md` novo. O antigo é o de `1ecf96f`.
- A linha do rule-map sobre o parágrafo do card de decisão diz "igual", mas o novo tirou "de decisão, que aparece no chat principal do projeto"; é descrição, não regra.
- O template tem 11.676 de 11.700 caracteres: qualquer acréscimo ao `SKILL.md` quebra o teste de tamanho e obriga a mover texto para um arquivo de apoio.
- Implementar, validar e concluir uma mudança, e o intake e a adoção, ficam sem trava no hook; é limite declarado no ADR-0079, na `docs/claude-code.md` e no CHANGELOG.

Suíte e gates: ver `aifw validate --change skill-short-references --write --json` abaixo, rodado depois desta seção.

Resultado: aprovado com ressalvas
