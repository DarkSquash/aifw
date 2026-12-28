# ADR-0077: Estrutura do hook e comandos novos (auditoria geral, etapa 4)

- Status: accepted; o limite sobre PR e comentário sob `writes: denied` foi revisto pelo [ADR-0080](ADR-0080-deny-discussion-writes.md); a parte do headroom do item 12 foi revista pelo [ADR-0086](ADR-0086-remove-headroom.md); a exclusão de arquivo do AIFW, citada no item 7, deixou de pedir pelo [ADR-0090](ADR-0090-ask-only-what-matters.md); a opção `changeScope`, citada no item 6, saiu pelo [ADR-0105](ADR-0105-drop-opaque-and-scope-options.md), e a orquestração segue valendo com `tasks.yaml` ilegível
- Date: 2026-12-20
- Impact: L3
- Change: `audit-structure-commands`, PRAC-24

## Contexto

Última etapa da auditoria geral de 2026-12-18. As etapas 1 a 3 ([ADR-0074](ADR-0074-audit-hook-reliability.md), [ADR-0075](ADR-0075-audit-cli-specs-adoption.md) e [ADR-0076](ADR-0076-audit-cuts-decisions.md)) deixaram para esta etapa três grupos, conferidos no código da `main` em `64e9ca8`:

- `python/aifw/hooks.py` com 1350 linhas e seis trabalhos;
- sobras do caminho do hook: regras que não faziam o que a doc dizia ou caminhos que o hook lia errado;
- comandos que faltavam: entender uma negação do hook, desligar o AIFW num projeto e sair de um impasse por decisão humana.

## Decisão

### Hook em quatro módulos

1. O hook fica dividido por trabalho, e não por evento: os eventos dividem funções (o Stop usa o log, o hook de pedidos usa o veredito), e um módulo por evento daria import em ciclo. A ordem de import é `hook_control` (que arquivo uma chamada escreve, plano aprovado, núcleo fixo), `hook_roles` (revisores, delegação e veredito), `hook_session` (log da sessão, Stop, início de sessão, pedido de aprovação pendente e o resumo do `runs show`) e `hooks`; nenhum módulo importa um que venha depois dele. As funções mudaram de lugar com o corpo igual.
2. `hooks.py` continua a entrada: fica com `classify`, `evaluate`, o hook de pedidos, `HANDLERS`, `handle` e `main`. `aifw-hook` e `python -m aifw.hooks` não mudam, nem o `settings.json` já gravado.
3. Os três módulos novos e o `indirect.py` entram nas listas do núcleo do hook: `orchestration.sessionPaths` deste repositório, `assessment.SENSITIVE_FILES` (o diff neles aciona o `aifw-security`) e o texto do `aifw-security`.

### Sobras do caminho do hook

4. **`externalServices.writes: denied` (sec-4).** Antes, a escrita num serviço fora da allowlist recebia o motivo da allowlist e virava pergunta. Agora `decide_action` confere `denied` antes da allowlist e devolve `policy-denies-external-write`, e só o motivo `service-not-allowlisted` vira pergunta: com `denied`, toda escrita externa é negada.
5. **`dataClassification` desconhecida (sec-7).** Antes, um valor fora de `public`, `internal`, `confidential` e `restricted` caía no caminho permissivo. Agora `common.data_classification` devolve `restricted` para esse valor, o hook e o avaliador usam a função, e o motivo diz `restricted, for the unknown dataClassification '<valor>'`. Só a regra de dados fecha; o resto do manifesto vale como está.
6. **`tasks.yaml` ilegível (hooks-6).** Antes, a mudança aprovada com o `tasks.yaml` ilegível era pulada, e a orquestração e o escopo deixavam de valer. Agora ela entra com plano vazio: a sessão principal continua sem editar arquivo do projeto, e com `changeScope: ask` toda edição fora da pasta da mudança pede. Um `change.yaml` ilegível continua sem contar como aprovado.
7. **Caminho do Git Bash no Windows (win-8).** Antes, `/c/Users/x` e `/tmp/x` viravam caminhos dentro do diretório atual. Agora `common.gitbash_path` converte `/x/resto` em `X:/resto` e `/tmp` no diretório temporário do sistema, só com `os.name == "nt"`, nos quatro pontos que olham arquivos: exclusão de arquivo do AIFW, padrões de glob, pasta de prints do `aifw-tester` e o script lido em `python x.py`. Nada é executado com o caminho convertido.
8. **`.git` de worktree (win-10).** Antes, o arquivo `.git` de um worktree e a pasta `.git` do checkout principal, fora da raiz, não eram núcleo fixo. Agora as ferramentas de edição negam os dois como `.git/`.
9. **Mensagens e a nota do `runs show` (sec-12, hooks-12).** A negação de orquestração e os comentários não dizem mais que arquivo de controle pede confirmação ([ADR-0056](ADR-0056-ask-only-delete-install.md)). A tupla `CONTROL` virou `RUNS_NOTE_PATHS`, em `hook_session`, porque o único leitor era a nota "AIFW control files edited" do `runs show`. O caminho do arquivo editado é calculado por uma função só, `edit_target`.
10. **Retenção dos vereditos.** O início de sessão apaga também `runs/verdicts/*.json` com mais de 30 dias, como já fazia com `runs/*.jsonl`.

### Comandos novos

11. **`aifw hook explain`.** Recebe `--command` (com `--tool`, padrão `Bash`), `--file` ou um payload do PreToolUse por `--input <arquivo>`, e devolve a decisão (`allow`, `ask` ou `deny`), os motivos e o tipo de cada parte do comando. Chama `evaluate` e `classify`, que só leem: não executa a chamada nem grava no log. Qualquer um roda, inclusive o agente, que ganha ao saber por que algo foi negado.
12. **`aifw claude disable`.** Desfaz o `enable` no `.claude/`: tira os hooks do AIFW de todos os eventos e mantém os da pessoa, apaga a skill e os subagentes cuja cópia confere com o carimbo, lista em `kept` as cópias editadas sem apagá-las e desliga o headroom (`enable_headroom(root, "off")`). Não mexe em `aifw.yaml` nem em `.aifw/`, e mostra `graphify hook uninstall` como passo da pessoa: os hooks de git do graphify são de outra ferramenta.
13. **`aifw impasse decide --reject` e `aifw impasse close`.** `decide --reject` grava a decisão com `approved: false` e devolve o caso a `OPEN`, com as edições congeladas. `close --id --reason --by` leva um caso não resolvido a `RESOLVED` sem revalidação, grava `closure` (`closedBy`, `closedAt`, `reason`, campo novo no schema) e descongela. `impasse open` com id repetido sai com erro do AIFW, sem traceback.
14. `claude disable` e `impasse close` são comandos da pessoa: entram em `shell.APPROVALS`, então o hook os nega no shell do agente, e a CLI aplica a mesma checagem de terminal das aprovações (console, `CLAUDECODE`, id do projeto digitado). `impasse decide`, com ou sem `--reject`, já estava na lista.

### Versão

15. O número da versão fica escrito em `pyproject.toml` e em `python/aifw/__init__.py`, e um teste falha quando os dois divergem. Testes, `scripts/verify_wheel.py` e o CI leem `aifw.__version__` ou o nome do wheel. Versão dinâmica no `pyproject.toml` foi descartada porque muda o `uv.lock` e o build.

## Limites conhecidos

- `hook explain` não avalia as regras de sessão: orquestração, delegação e pedido de aprovação pendente. A saída diz isso; a decisão real numa sessão pode ser mais restrita.
- Com `writes: denied`, a discussão de pull request sob `remoteMutation: branches` (PR e comentário em PR) seguia a regra de `remoteMutation`, não a de escrita externa. O [ADR-0080](ADR-0080-deny-discussion-writes.md) mudou isso: com `denied`, PR e comentário também são negados.
- A conversão de `/tmp` usa o diretório temporário do sistema (`tempfile.gettempdir()`), que pode não ser o `/tmp` que o Git Bash da pessoa monta.
- `claude disable` não desfaz as entradas do `.gitignore`, as cópias `.bak` deixadas pelo `enable` nem os hooks do graphify.
- A nota do `runs show` casa por trecho do caminho gravado no log, então um arquivo com um desses trechos no nome também entra na nota.

## Fora desta etapa

- Assets (`schemas/`, `templates/`, `profiles/`, `policies/`, Constituição) dentro do pacote e apagar o `setup.py`: mexe em centenas de referências e nas regras de risco por caminho, e o bug que motivou a ideia (cli-3) foi corrigido com uma linha na etapa 2.
- Caminho rápido de leitura no hook: medido em Windows, uma chamada custa cerca de 290 ms, 120 ms de subida do Python e 100 ms de imports; o caminho rápido pouparia uns 50 ms e criaria um segundo caminho de decisão para manter.
- Suíte em paralelo com `pytest-xdist`: antes desta etapa eram 1819 testes em 260 s, nenhum acima de 3,4 s. O ganho real é rodar em paralelo, e dependência nova é decisão do dono.
- `.gitattributes` no `init`, subir o nível por confiança baixa do avaliador e saúde da governança no `doctor`: sem defeito reproduzido, ou já cobertos por `intake status` e `adopt status`.
- Declarar `referencing`: o `jsonschema` já o exige, e declarar muda o `uv.lock`.
- Fixar as actions do CI por hash (cli-10): ficou fora do escopo aprovado desta etapa.
- Limpar os donos de pedido de aprovação: é um arquivo pequeno por mudança, e a ausência dele tem significado para o hook.
- Emenda à Constituição e a `policies/core.yaml`, que ainda citam effective policy: emendar a Constituição tem rito próprio.
- Reaprovar o Charter e refazer a adoção deste repositório: são aprovações da pessoa, no terminal dela.

## Consequências

- Projeto com `writes: denied` passa a ter negada a escrita em serviço fora da allowlist, que antes pedia confirmação. É o que a doc já dizia.
- `aifw.yaml` com classificação digitada errada passa a valer `restricted`: o avaliador não envia o pedido e escritas externas são negadas. Corrigir o valor desfaz.
- Código de terceiros que importava um nome interno de `aifw.hooks` pode não achá-lo; o pacote não promete API de módulo.
- O texto do `aifw-security` mudou: um projeto precisa rodar `aifw claude enable` de novo para atualizar a cópia (`aifw claude check` acusa).

## Reversão

Reverter o commit do squash. Nenhum dado é migrado; o campo `closure` só aparece em casos fechados por `impasse close`, e um schema antigo o recusaria.
