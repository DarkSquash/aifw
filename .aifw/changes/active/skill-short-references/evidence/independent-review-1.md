# Revisão independente, rodada 1

## Security

Modelo: gemini-4-neon-high; conversation_id: 850a7e0c-76f1-49d3-a3c5-9ba67af18d91

Achado provado: nenhum. A regra nova é o último termo das negações, então nenhuma negação anterior deixou de valer; `enable` e `disable` preservam arquivo da pessoa.

Ressalvas: leitura de cópia da skill em outro checkout conta (mesmo texto; aceito, um worktree pode carregar a skill da pasta principal); falha ao ler o log da sessão vira confirmação, nunca liberação (D3); formas de comando que escapam da expressão (ver achado 2 do adversário); `.bak` sobrescrito por um segundo `enable` (já era assim no `SKILL.md`); linha de heredoc ou de mensagem que começa com o comando é negada (ver achado 1).

## Adversário

Modelo: Claude (fallback); o Gemini ficou sem saída até o `timeout 300` em duas tentativas.

1. Provado, média: buscar um dos comandos com alternância (`grep -rnE "gh pr view|gh pr create" docs`) ou citá-lo numa linha de mensagem de commit é negado. `hook_session.py`, `REFERENCE_STEPS`; contraria "citar um desses comandos numa busca não é negado".
2. Provado, média: formas comuns do mesmo passo passam sem leitura: `GH_PROMPT_DISABLED=1 gh pr create`, `gh.exe pr create`, `timeout 60 gh pr create`, `if ...; then gh pr create; fi`, `uv run --no-sync aifw spec archive x`, `"C:/x/aifw.exe" spec archive x`.
3. Provado, média: regras que valem para toda tarefa (não remover gate, `aifw validate --level`, `code-review`, `map build`, códigos de saída, `aifw assess report`) foram para `mudancas.md`, e o índice não manda lê-lo numa tarefa sem spec change; depois de compactar no meio de um impasse, nada manda reler `intake-impasse.md` antes de `attempt` ou `review`.

Ressalvas: `--help` também é negado; a frase do `SKILL.md` sobre `aifw hook explain` não cita a leitura obrigatória; a instrução de usar `aifw-explorer` e `aifw-quick` virou só descrição; a cópia instalada tem 11.999 caracteres; `docs/claude-code.md` ainda diz que a skill "ignora a seção" da Multica.

Resultado: reprovado
