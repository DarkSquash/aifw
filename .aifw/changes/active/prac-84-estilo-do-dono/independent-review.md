# Revisão independente — prac-84-estilo-do-dono

## Security

Modelo: gemini-4-neon-medium; conversation_id: c9882577-9e56-495c-be75-32b684713345

Achados provados: nenhum.

Ressalvas: (1) nome do app de origem em arquivos da pasta da mudança, num repositório público (baixa); (2) observação do Neon sobre `EC/VN` não confirmada; (3) o install sobrescreve uma `my-style` própria sem backup, comportamento documentado no ADR-0110.

Verificado: caminhos de cópia literais; o pacote "Código" só acrescenta exigência; a skill não tem trecho, tabela, banco nem segredo.

## Adversário

Modelo: gemini-4-neon-medium; conversation_id: 64219147-88df-4d81-86ea-013d04f64304

Achados provados: nenhum.

Verificado: test_skill_gate e test_hardening (121 passed), test_hooks -k "enable or install" (14 passed); template entra no wheel; tabela do dono com o pacote e skill instalada igual ao template; pacotes somam; executor e quick têm a ferramenta Skill.

Ressalvas: ADR-0100 sem apontar o ADR-0110; resumo do change.yaml com o nome antigo; `aifw claude check` não confere a `my-style`; HOW_TO_USE.md:64 e docs/cli.md:28 citam só o `/aifw`; `Skills: nenhuma` dispensa a skill (comportamento do ADR-0100); teste do install não prova a sobrescrita; conflito previsto com a origin/main no CHANGELOG.

## QA

Base: origin/main 6e53fcc, HEAD 1b3b312, mais as alterações sem commit na pasta da mudança.

### Critérios e cenários

| Item | Evidência | Situação |
| --- | --- | --- |
| Skill `my-style` com regras de qualquer linguagem (identificadores em inglês, comentários em português) e seção do que não copiar com motivo | `templates/claude/skills/my-style/SKILL.md` (29 linhas): regra 4; seção "Fora do estilo". Pedido do dono coberto: papel no nome e arquivo igual à classe (regra 3), texto de tela aberto (regra 4), arquitetura aberta (regra 2) | coberto (ver ressalva 1) |
| Sem trecho, nome de tabela, banco ou dado de negócio do app | Comparação das 100 linhas adicionadas fora de `.aifw/changes` com os 218 `.dart` do app (só leitura): 0 linhas iguais; dos 241 nomes de classe e tabela extraídos, só `ClientePage`, exemplo genérico previsto no plano | coberto |
| `aifw claude install` instala a skill; o teste prova (SCN-SKILL-GATE-MY-STYLE-INSTALL) | `tests_python/test_skill_gate.py::test_install_copies_the_owner_style_skill` (duas execuções, bytes iguais ao template); o build gerou `templates/claude/skills/my-style` no pacote | coberto |
| Tabela do template exige a skill (SCN-SKILL-GATE-MY-STYLE-PACK) | `test_code_pack_requires_the_owner_style` com `.dart` e `.py`; `templates/claude/skill-packs.yaml` | coberto |
| Tabela do dono exige a skill | `~/.claude/skill-packs.yaml`: pacote "Código" `required`, tabela `enabled: true`; `~/.claude/skills/my-style/SKILL.md` idêntico ao template (`cmp`) | coberto |

### Suíte e gates

- Testes ligados ao diff: `test_skill_gate.py` e `test_hardening.py`, 121 passed; `test_hooks.py -k "enable or install"`, 14 passed. Não há gate `tests`: a suíte inteira fica no CI do PR.
- `aifw validate --change prac-84-estilo-do-dono --json` (uma vez, antes desta seção): build, cli-docs, context-integrity, lint, manifest, project-map, secret-scan, session-conformance e typecheck passaram; `blocked` só em `independent-review`, por faltar a linha `Resultado:`. Não rodei de novo.

### Textos em vigor

Procurado: `estilo-do-dono`, `estilo do dono`, `revendedor`, `install_command`, `claude install`, `skill-packs`, `skills/aifw`, `/aifw command`, "só o comando", "Tela Flutter", `SKILL-GATE`, em docs, README, HOW_TO_USE, ADRs, specs vigentes, templates, código, testes, scripts e CHANGELOG.

- Nenhum trecho ficou falso. HOW_TO_USE, docs/claude-code.md, docs/cli.md, ADR-0100 e CHANGELOG (com "Atenção ao atualizar") acompanham a mudança; o ADR-0016 já está emendado nesse ponto pelo ADR-0100; a spec vigente continua verdadeira e recebe o delta no arquivamento.
- Incompleto: a ajuda da CLI (ressalva 2).
- `revendedor`: só no `change.yaml` (conhecido e aceito) e, no HEAD, em `design.md`, `plan.md` e `proposal.md`, já retirado na árvore de trabalho (ressalva 3).

### Padrões (eixo Standards)

Nenhuma violação de padrão documentado nem smell que valha registro. `hooks.py` e `skill_gate.py` não mudaram. Sem `docs/project-blueprint.md`, sem linha de mapa.

### Ressalvas

1. `SKILL.md`, regra 6 (vírgula no último argumento ao quebrar a chamada): em Java e C# a vírgula sobrando numa chamada é erro de sintaxe, e o pacote "Código" cobre `*.java` e `*.cs`; o ADR-0110 diz que as regras "valem em qualquer linguagem". O texto segue o plano aprovado; correção possível: "onde a linguagem permitir". Decisão da pessoa.
2. `python/aifw/cli.py:169` e `docs/cli-reference.generated.md:471`: a ajuda diz "install the /aifw command and the skills gate" e omite a `my-style`, que `docs/cli.md:28` já cita.
3. Antes do PR: fazer commit das alterações em `design.md`, `plan.md`, `proposal.md` e `tasks.yaml` (o HEAD ainda cita o app). A branch não foi enviada, e o commit 8f5412a guarda o texto antigo no histórico: se o nome não deve aparecer no repositório público, juntar os commits antes do push. Decisão da pessoa. O título em `tasks.yaml` ainda diz `estilo-do-dono`.

Resultado: aprovado com ressalvas
