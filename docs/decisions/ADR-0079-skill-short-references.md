# ADR-0079: Skill aifw-workflow curta, com arquivos de apoio de leitura obrigatória

- Status: accepted
- Date: 2026-12-22
- Impact: L2
- Change: `skill-short-references`, PRAC-30

## Contexto

Depois de compactar a conversa, o Claude Code devolve só os primeiros 5.000 tokens de cada skill. O `SKILL.md` do `aifw-workflow` tinha 27,5 mil caracteres: as regras do fim (revisão, limites do hook, impasse) sumiam sem aviso, e o agente seguia o fluxo sem elas.

## Decisão

1. O `SKILL.md` fica com no máximo 11.700 caracteres no template, para que a cópia instalada (com o carimbo) tenha no máximo 12.000; o teste mede os dois. Traz a cascata, as aprovações, as regras de trabalho e um índice "Antes de ... leia ...", com o arquivo de cada passo: `mudancas.md` também antes de implementar, validar ou concluir qualquer mudança, com ou sem spec; `intake-impasse.md` antes de qualquer `aifw impasse`. O índice diz que o hook só nega os passos listados abaixo e que a leitura nos demais casos é obrigação do agente. As regras que valem para toda tarefa (não remover gate, comando que falhou não é aprovação, usar `aifw-explorer` e `aifw-quick`), os códigos de saída do `aifw` e a regra da resposta de aprovação ficam no `SKILL.md`.
2. O detalhe vai para quatro arquivos em `references/`: `revisao.md`, `mudancas.md`, `multica.md` e `intake-impasse.md`. O texto muda de lugar e perde só a repetição; nenhuma regra é criada, afrouxada ou removida (`evidence/rule-map.md` do change lista onde cada uma ficou; o arquivo não está na main, só no PR 62, commit 47fd0bf, e é anterior aos códigos de saída e à regra da resposta de aprovação, que entraram no `SKILL.md` depois, PRAC-37). `aifw claude enable`, `check` e `disable` tratam os cinco arquivos como tratavam o `SKILL.md`; o `enable` devolve também `referenceBackups`.
3. O hook nega o passo cujo arquivo não foi lido, por agente. Lê o comando com o leitor de shell de `shell.py` (`simple_commands`: `split_heredocs`, `segments` e `program`, que já tratam atribuições, `timeout`, `uv run`, `python -m`, `.exe` e caminho), então citar o comando numa busca, mensagem de commit ou heredoc, ou pedir `--help`/`-h` (que, logo depois de outra opção, é valor dela, não ajuda), não nega, e, se o texto for ilegível, o hook procura o passo em qualquer ponto do texto, sem os corpos dos heredocs (uma citação rara pode custar uma leitura à toa; ficam sem trava as formas que o hook não vê, como `bash -c '...'`, `gh pr new`, `gh pr -R o/r create`, a expansão vazia antes do `-h` (`gh pr create --title $EMPTY -h`) e, no PowerShell, `$x = gh pr create`): chamar um revisor exige `revisao.md`; `aifw spec new`, `request-approval` e `archive` exigem `mudancas.md`; `gh pr create` exige `multica.md` (só com `spec.multica` no `aifw.yaml`); `aifw impasse open` exige `intake-impasse.md`. O `PreToolUse` grava no log da sessão uma entrada `Reference` (com o `agent_id`) quando vê um `Read` do arquivo inteiro, sem `offset` nem `limit`. A leitura de um agente não libera outro da mesma sessão.
4. `SessionStart` passa a gravar o `source`; com `compact` ou `clear` a leitura volta a ser exigida, com `resume` não.
5. Arquivo ausente nega do mesmo jeito, e o motivo manda rodar `aifw claude enable`.

## Alternativas recusadas

- Várias skills: o `description` de cada uma entra no contexto o tempo todo e o agente decidiria sozinho quando carregar cada uma; o corte seria o mesmo, sem trava.
- Só cortar o `SKILL.md`: perde regras que o hook não cobre.
- Só instruir ("leia X antes de Y") sem trava: depois de compactar, a instrução some junto com o resto, que é o problema de origem.
- Perguntar à pessoa em vez de negar: o agente resolve sozinho lendo o arquivo; perguntar gastaria a pessoa.

## Consequências e limites

- Uma negação e uma leitura por arquivo em cada sessão, e de novo depois de compactar ou limpar.
- Projeto com o `aifw` atualizado e sem `aifw claude enable` tem o primeiro passo coberto negado, com o comando que corrige.
- O hook prova a abertura do arquivo, não que o agente o entendeu ou o seguiu.
- Sem trava: intake e adoção, e PR aberto por outra via que não `gh pr create`. A trava também não é configurável no `permissions.yaml`.
- O 12.000 (11.700 no template, mais o carimbo) é estimativa: cabe em 5.000 tokens com folga até 2,4 caracteres por token; a contagem exata depende do tokenizador.

## Reversão

Reverter o commit, reinstalar o `aifw` e rodar `aifw claude enable`. As entradas `Reference` no log são ignoradas pela versão anterior; os `references/` ficam órfãos e `disable` os apaga se intactos.
