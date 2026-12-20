# Design — Estrutura do hook e comandos novos (auditoria geral, etapa 4)

## Context

Estado na `main` (`64e9ca8`), conferido no código:

- `python/aifw/hooks.py` tem 1350 linhas e seis trabalhos: que arquivo uma chamada escreve e se é do plano ou do núcleo fixo (linhas 37 a 380), papéis e delegação (382 a 538), decisão (540 a 912), log da sessão e Stop (914 a 1132), hook de pedidos (1134 a 1242) e entrada mais o resumo do `runs show` (1244 a 1350). As dependências entre as partes vão quase todas num sentido só. As exceções: `session_name` (usada por todas), e `stop`, que chama `awaiting_reply`, que chama `requested_here` e `approval_owner`.
- Os testes usam o hook quase só pela fronteira de processo: `hooks.HANDLERS` em 5 lugares, `hooks.handle` em 3, `hooks.evaluate` em 1 e um `monkeypatch.setattr(hooks, "evaluate")`. O `cli.py` importa `summarize_runs`. A entrada é `aifw-hook = "aifw.hooks:main"`.
- Os arquivos do núcleo do hook são nomeados em: `.aifw/permissions.yaml` (`orchestration.sessionPaths`), `assessment.SENSITIVE_FILES`, `.aifw/catalog.yaml`, `templates/claude/agents/aifw-security.md` e cenários de três specs.
- `permissions.decide_action` só aplica `writes: denied` quando a decisão ainda não é negar; fora da allowlist o motivo continua sendo a allowlist, e `hooks.item_findings` rebaixa esse caso para pergunta (sec-4).
- `hooks.project_settings` e `assessment.settings` leem `dataClassification` sem conferir o valor; um valor desconhecido cai no caminho permissivo (sec-7).
- `hooks.approved_plans` pula a mudança aprovada quando o `tasks.yaml` não lê, e com isso a orquestração e o escopo deixam de valer (hooks-6).
- `deletes_aifw`, `pattern_files`, `screens_mkdir` e `indirect.local_file` fazem `Path(palavra)`; no Windows `/c/Users/x` e `/tmp/x` não são absolutos e viram caminho dentro do diretório atual (win-8).
- `control_target` devolve nada para alvo fora da raiz, salvo `.claude/settings*`, e o teste `startswith(".git/")` não casa com o arquivo `.git` de um worktree (win-10).
- A tupla `CONTROL` só é lida em `summarize_runs`, para uma nota; o comentário dela e a mensagem de `session_edit` ainda descrevem a regra de antes do ADR-0056 (sec-12, hooks-12).
- `session_start` apaga os `runs/*.jsonl` com mais de 30 dias; `runs/verdicts/` nunca é limpo.
- Não existe `claude disable`; `docs/claude-code.md` descreve o desligamento à mão. `claude.py` já tem `without_ours` (tira só os hooks do AIFW) e `enable_headroom(root, "off")`.
- `impasse.apply_human_decision` só aceita `approved` verdadeiro, e nenhum comando leva um caso a `RESOLVED` sem revalidação.
- O número `0.5.0` está escrito à mão em `pyproject.toml`, `python/aifw/__init__.py`, `.github/workflows/ci.yml`, `scripts/verify_wheel.py` (2) e `tests_python/test_cli.py` (2).
- Medido em Windows: uma chamada do hook custa cerca de 290 ms (120 ms de subida do Python, 100 ms de imports); a suíte tem 1819 testes em 260 s e nenhum passa de 3,4 s.

## Approach

1. Divisão. Três módulos novos, importados pelo `hooks.py`, nesta ordem de dependência: `hook_control.py`, depois `hook_roles.py`, depois `hook_session.py`, depois `hooks.py`. Nenhum módulo importa o que vem depois dele. O que cruza a ordem desce para o módulo mais baixo que precisa: `session_name` e as constantes de ferramenta vão para o `hook_control.py`; `approval_owner`, `requested_here` e `awaiting_reply` vão para o `hook_session.py`. `summarize_runs` vai para o `hook_session.py` e o `cli.py` passa a importar de lá. O `hooks.py` fica com `classify`, `evaluate`, `pre_tool_use`, `user_prompt`, `HANDLERS`, `handle` e `main`, e reexporta só o que os testes já usam por `hooks.<nome>`. Cada função é movida com o corpo igual; a conferência é um script que compara, por nome, o código de cada função antes e depois.
2. Listas do núcleo. `sessionPaths` deste repositório, `SENSITIVE_FILES`, a fonte do componente no catálogo e o texto do `aifw-security` passam a nomear os quatro módulos, o `shell.py` e o `indirect.py`.
3. sec-4. Em `decide_action`, `writes: denied` é conferido antes da allowlist e devolve `policy-denies-external-write`; em `item_findings`, só o motivo `service-not-allowlisted` é rebaixado para pergunta.
4. sec-7. Uma função em `common.py` devolve a classificação do manifesto e troca valor desconhecido por `restricted`; o hook e o avaliador passam a usá-la, e o motivo cita o valor lido.
5. hooks-6. `approved_plans` separa as duas leituras: com `approval` no `change.yaml` e `tasks.yaml` ilegível, a mudança entra com plano vazio.
6. win-8. Uma função em `shell.py` converte `/x/resto` em `X:/resto` e `/tmp` no diretório temporário, só com `os.name == "nt"`, aplicada nos quatro pontos do contexto.
7. win-10. No ramo fora da raiz de `control_target`, um alvo com a pasta `.git` no caminho conta como `.git/`; dentro da raiz, `text == ".git"` também.
8. sec-12 e hooks-12. Corrigir a mensagem de `session_edit` e os dois comentários, renomear `CONTROL` para o que ela é e alinhar `docs/security.md` ao ADR-0056. O cálculo "caminho do arquivo editado, absoluto e resolvido" vira uma função usada nos quatro lugares que o repetem.
9. Retenção. O laço de `session_start` passa a cobrir `runs/verdicts/*.json`.
10. `aifw hook explain`. Recebe a chamada por `--tool` e `--command` (ou `--file`), ou um payload JSON por `--input <arquivo>`; chama `shell.analyze` e `hooks.evaluate`, que só leem, e imprime decisão, motivos e a classificação de cada parte. Não chama `pre_tool_use`, então não grava log. A saída diz que as regras de sessão (orquestração, delegação e pedido pendente) não entram.
11. `aifw claude disable`. Usa `without_ours` em todos os eventos, apaga a skill e os subagentes cujo conteúdo confere com o carimbo, lista os editados sem apagar, chama `enable_headroom(root, "off")` e mostra `graphify hook uninstall` como passo da pessoa. Entra em `shell.APPROVALS` (o hook nega no shell do agente) e passa pela mesma checagem de terminal das aprovações.
12. Impasse. `impasse decide --reject` grava a decisão com `approved` falso e devolve o caso a `OPEN`. `impasse close --id --by --reason` leva um caso não resolvido a `RESOLVED`, com `closure` no registro (campo novo no schema). `impasse close` entra em `shell.APPROVALS` e os dois passam pela checagem de terminal. `impasse open` com id repetido vira `AifwError`.
13. Versão. Testes, `verify_wheel.py` e o CI leem `aifw.__version__` ou usam o nome do wheel por padrão de arquivo; um teste compara `pyproject.toml` com `__version__`.
14. Documentação. ADR-0077, CHANGELOG, `docs/claude-code.md` (desligar pelo comando), `docs/security.md`, `HOW_TO_USE.md`, skill, catálogo e mapa regenerados, referência da CLI regenerada.

## Decisions

- Quatro módulos, não um por evento: os eventos dividem funções (o Stop usa o log, o hook de pedidos usa o veredito), e um módulo por evento criaria imports em ciclo.
- `hooks.py` continua sendo a entrada e o lugar de `evaluate`: nada muda para quem instala nem para o `settings.json` já gravado.
- Classificação desconhecida vale `restricted`, e não "manifesto inválido pede confirmação de tudo": o erro fecha só a regra de dados, que é a que o valor governa.
- `hook explain` não é comando da pessoa: só lê, e o agente também ganha ao saber por que algo foi negado.
- `claude disable` não roda o graphify: os hooks de git do graphify são de outra ferramenta, que a pessoa pode querer manter.
- A versão fica em dois lugares com um teste, em vez de versão dinâmica no `pyproject.toml`, que mudaria o `uv.lock` e o build.
- Sem caminho rápido de leitura no hook e sem `pytest-xdist`: os números medidos não pagam o custo (ver Non-goals da proposta).
- ADR novo: ADR-0077.

## Risks and rollback

- A divisão pode mudar comportamento por engano (import esquecido, nome que some). Mitigação: funções movidas com corpo igual, conferidas por script; a suíte inteira roda sem mudança nos testes além de import; o `aifw-security` revisa o diff.
- Um teste ou script de terceiros que importa um nome interno de `aifw.hooks` deixa de achá-lo. O pacote não promete API de módulo; o CHANGELOG avisa.
- `writes: denied` passa a negar onde antes perguntava (serviço fora da allowlist). É o que a doc já dizia; o CHANGELOG avisa.
- Um `aifw.yaml` com classificação digitada errada passa a ser tratado como `restricted`: o avaliador para de enviar e escritas externas são negadas, com o motivo citando o valor. Corrigir o valor desfaz.
- A conversão de caminho do Git Bash pode errar um caminho POSIX real em Windows (WSL não passa pelo hook). Só vale em `os.name == "nt"` e só para as checagens de arquivo, nunca para executar.
- Rollback: reverter o commit do merge. Nenhum dado é migrado; o campo `closure` do impasse só aparece em casos fechados pelo comando novo.
