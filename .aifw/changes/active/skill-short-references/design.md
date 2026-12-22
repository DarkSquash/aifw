# Design — Skill aifw-workflow curta, com arquivos de apoio de leitura obrigatória

## Context

- `templates/claude/skills/aifw-workflow/SKILL.md`: 26.615 caracteres; "Mudanças e evidências" (7.281) e "Modelos por classe" (7.703) somam 56%.
- O `PreToolUse` já recebe `Read`, `Agent` e os shells, e é síncrono; o `PostToolUse` é assíncrono e não recebe `Read`.
- O log da sessão (`.aifw/runs/<sessão>.jsonl`) já aceita gravação simultânea, já é apagado depois de 30 dias e é núcleo fixo, que o agente não edita.
- A mudança `review-delays` (PRAC-29, ADR-0078) edita o mesmo `SKILL.md` e o `hooks.py`. A implementação daqui só começa depois do merge dela, a partir da `main` atualizada, e leva para os arquivos novos o texto que ela mudou.

## Approach

### Texto

| Seção atual | Destino |
| --- | --- |
| Entrada e escopo, com a lista do que exige aprovação | `SKILL.md` |
| Regras de trabalho | `SKILL.md` |
| Modelos por classe: tabela da cascata, tabela de subagentes, delegar pelo nome, subir e nunca descer, governança pelo risco, edição negada à sessão | `SKILL.md` |
| Modelos por classe: ordem dos revisores, gatilhos, Neon, perfil de revisão, brief dos revisores | `references/revisao.md` |
| Mudanças e evidências, item 7: etapas da revisão independente, rodadas e linha `Resultado:` | `references/revisao.md` |
| Mudanças e evidências, o resto; Fechamento de uma mudança com specs | `references/mudancas.md` |
| Linha `AIFW: <complexidade> <nível>` no PR, regra do Stop e verificação sem `\| tail` | `SKILL.md` |
| Trabalho com a Multica | `references/multica.md`; no `SKILL.md` fica uma linha: só com `spec.multica` |
| Intake e adoção; Documentação existente; Impasse | `references/intake-impasse.md`; no `SKILL.md` ficam a proibição de contornar aprovação humana e "abra um caso na primeira correção que falhar" |
| Limites da integração | `SKILL.md`, enxuto |

O `SKILL.md` traz um índice "Antes de ... leia ...", com a ferramenta Read e o arquivo inteiro. O texto movido vai como está, tirando só o que se repete. `evidence/rule-map.md` lista cada parágrafo ou item antigo e onde ficou.

### Instalador (`python/aifw/claude.py`)

Uma tupla `SKILL_FILES` com `SKILL.md` e os quatro `references/*.md`. `enable`, `check` e `disable` percorrem a tupla com as funções que já existem (`install_template`, `current_copy`, `untouched`). `disable` remove também a pasta `references/` vazia. O resultado do `enable` mantém `skill` e `skillBackup` e ganha `referenceBackups`. O empacotamento já copia `templates/` inteiro.

### Hook

Em `hook_session.py`:

- `note_reference(root, payload)`: numa chamada `Read` sem `offset` nem `limit`, de um arquivo que existe e cujo caminho termina em `.claude/skills/aifw-workflow/references/<nome>.md`, grava `{"tool": "Reference", "reference": "<nome>", "agent": "<agent_id>"}` no log da sessão (`agent` vazio na sessão principal). O sufixo basta porque, num worktree, a skill pode vir da pasta principal.
- `unread_reference(root, payload)`: descobre o arquivo que a chamada exige e devolve o motivo da negação quando não há no log uma leitura dele com o mesmo `agent` depois do último `SessionStart` com `source` `compact` ou `clear`.
- `session_start` passa a gravar o `source`.

| Chamada | Arquivo |
| --- | --- |
| `Agent` ou `Task` com `subagent_type` em `REVIEWERS` | `revisao.md` |
| `aifw spec new`, `request-approval` ou `archive` | `mudancas.md` |
| `gh pr create`, com `spec.multica` no `aifw.yaml` | `multica.md` |
| `aifw impasse open` | `intake-impasse.md` |

Os comandos saem do leitor de shell de `shell.py` (`simple_commands`, que usa `split_heredocs`, `segments`, `program` e `split_embedded`): cada comando simples dá o programa e os argumentos, comparados com `aifw spec new|request-approval|archive`, `aifw impasse open` e `gh pr create`. Palavras como `if`, `then`, `do`, `!`, `{` e `(` antes do comando, atribuições, `timeout`, `uv run`, `python -m`, `.exe` e caminho são vistos; citar o comando numa busca, mensagem de commit ou corpo de heredoc, ou pedir `--help`/`-h`, não conta; se o leitor não entende o texto (aspas abertas, aspas escapadas que ele não lê), o hook procura o passo em qualquer ponto do texto, sem o corpo dos heredocs; nesse caso raro uma citação pode custar uma leitura à toa, e ficam sem trava as formas que o hook não vê, como `bash -c '...'`, `gh pr new`, `gh pr -R o/r create` e, no PowerShell, `$x = gh pr create`. Continuação de linha (`\` ou, depois de espaço, crase no fim) é juntada antes da leitura, e crase escapada não abre substituição de comando. `-h` e `--help` contam só como estão escritos (`-H` do `gh` é `--head`). O índice do `SKILL.md` manda ler `mudancas.md` antes de implementar, validar ou concluir qualquer mudança e `intake-impasse.md` antes de qualquer `aifw impasse`; o hook só nega os passos da tabela acima, a leitura nos demais casos é obrigação do agente. `pre_tool_use` chama as duas funções junto das outras negações, depois do congelamento do plano pendente. O motivo diz o arquivo e, se ele não existir, manda rodar `aifw claude enable`.

## Decisions

- **Negar, não perguntar.** O agente resolve sozinho lendo o arquivo; perguntar gastaria a pessoa.
- **Log da sessão, não um arquivo novo.** Já tem retenção, gravação simultânea e proteção.
- **Marcar no `PreToolUse`.** O `PostToolUse` é assíncrono: a chamada seguinte poderia chegar antes da marca.
- **A regra vale por agente.** O `aifw-executor` e o `aifw-quick` têm todas as ferramentas e a definição deles não cita PR, spec nem impasse; sem a trava, um deles abriria um PR sem os passos da Multica. A sessão e os subagentes dividem o `session_id`, por isso a leitura é marcada com o `agent_id`.
- **Arquivo ausente nega com o comando de correção.** Liberar esconderia uma instalação pela metade.
- **12.000 caracteres na cópia instalada (11.700 no template).** Cabe em 5.000 tokens com folga de até 2,4 caracteres por token; é estimativa, a contagem exata depende do tokenizador.

## Risks and rollback

- Projeto com o `aifw` atualizado e sem `aifw claude enable`: o primeiro passo coberto é negado com o comando que corrige. Entra em `docs/migrations.md`.
- Regra perdida na mudança de lugar: `evidence/rule-map.md` e os testes de texto atuais, que passam a ler a skill inteira (os cinco arquivos).
- Conflito com a PRAC-29: a implementação espera o merge dela.
- Custo: uma negação e uma leitura por arquivo em cada sessão, e de novo depois de compactar.
- Rollback: reverter o PR, reinstalar o `aifw` e rodar `aifw claude enable`; as entradas `Reference` no log são ignoradas pela versão anterior.
