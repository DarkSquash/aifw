# AIFW no Claude Code

O AIFW fica desligado até você habilitá-lo num projeto. Nada roda nas sessões de projetos que não o usam.

## Instalação (uma vez por máquina)

Requisitos: Python 3.11 ou superior, [uv](https://docs.astral.sh/uv/), [Git](https://git-scm.com/) e Claude Code.

```powershell
uv tool install C:\caminho\para\aifw
aifw claude install
```

- O primeiro comando instala os executáveis `aifw` e `aifw-hook` no PATH (`~/.local/bin`). Com `--editable`, mudanças na pasta do AIFW valem na hora, sem reinstalar.
- O segundo copia o comando `/aifw` para `~/.claude/skills/aifw/`. Esse comando só roda quando você o digita; o Claude não o aciona sozinho.

Confira com `aifw --version`. Se o uv avisar que a pasta de executáveis não está no PATH, rode `uv tool update-shell` e abra um terminal novo.

## Atualização automática no Windows

`scripts/update-local.ps1` mantém o `aifw` instalado e a pasta principal iguais à `main` do GitHub, sem rodar `git pull`, `uv tool install --force .` e `aifw claude enable` à mão (ADR-0081). Uma tarefa agendada `aifw-update`, do seu usuário e sem janela, roda a cada 10 minutos:

- sem commit novo na `origin/main`, termina em segundos; sem internet, só grava no log;
- com `.aifw/runs/*.jsonl` da pasta principal ou de `.claude/worktrees/*` alterado há menos de 15 minutos, espera a próxima rodada;
- senão, `uv tool upgrade aifw-cli`; com a pasta principal na `main`, `git merge --ff-only --no-overwrite-ignore origin/main` e `aifw claude enable`. Em outra branch, só a instalação é atualizada e o commit fica pendente até a pasta voltar à `main`. Nunca troca de branch nem mexe em alterações locais;
- falha: o `msg.exe` avisa uma vez por commit e a próxima rodada tenta de novo.

Ligar (uma vez, na pasta principal do aifw, não numa worktree, e com as sessões paradas; troca a instalação para a `main` do GitHub e registra a tarefa):

```powershell
powershell -ExecutionPolicy Bypass -File scripts\update-local.ps1 -Install
```

O log e o estado ficam em `%LOCALAPPDATA%\aifw` (`update.log`, `applied`, `notified` e a cópia do script que a tarefa roda). Para desligar: `Unregister-ScheduledTask -TaskName aifw-update -Confirm:$false`; para voltar à instalação local, `uv tool install --force .` na pasta do aifw, sem sessão aberta.

## Habilitar num projeto

Abra o Claude Code na pasta do projeto e digite:

- `/aifw new` — projeto do zero: inicializa o control plane e conduz a entrevista do intake.
- `/aifw adopt` — projeto que já existe: inicializa com `--existing`, faz o discovery e pede sua aprovação do que foi encontrado.

Os dois rodam `aifw claude enable`, que grava no próprio projeto:

- `.claude/settings.json`: o hook `aifw-hook`, mesclado com o que já existir no arquivo (numa entrada que tem também um hook seu, só o comando do AIFW é trocado; um `hooks` com forma inesperada é recusado com `POLICY_CONFLICT`, sem gravar);
- `.claude/skills/aifw-workflow/SKILL.md`: o fluxo do AIFW para o Claude seguir neste projeto, com até 12.000 caracteres (o Claude Code devolve só os primeiros 5.000 tokens de uma skill depois de compactar), e `references/revisao.md`, `mudancas.md`, `multica.md` e `intake-impasse.md`, o detalhe que o hook exige ler antes de cada passo (ADR-0079);
- `.claude/agents/aifw-*.md`: os subagentes por papel, com modelo e esforço fixos (veja [Modelos](#modelos));
- graphify, só se o `graphify` estiver no PATH fora da raiz do projeto (um executável achado dentro do projeto é pulado, com aviso): `graphify-out/` no `.gitignore` (salvo se a pasta já existir), o grafo inicial (`graphify update .`, só sem `graphify-out/graph.json`) e os git hooks (`graphify hook install`, só com `.git` e sem `core.hooksPath`). Não toca em `.claude/settings.json` nem em `CLAUDE.md`. O `hook install` também grava o merge driver em `.git/config` e acrescenta a linha do merge driver ao `.gitattributes` versionado.

Se você editou um arquivo da skill ou um subagente, o `enable` guarda a sua versão em `<arquivo>.bak` (o resultado lista os da skill em `skillBackup` e `referenceBackups`) antes de substituí-la, só quando a cópia foi editada: uma cópia intacta de outra versão é trocada sem `.bak` (o carimbo traz o sha256 do corpo instalado). Abra uma nova sessão depois de habilitar, para o hook e a skill carregarem. Se o projeto usa git, versione `.claude/settings.json`, que leva os hooks a quem clonar o projeto. A skill `aifw-workflow` e os subagentes `aifw-*` são cópias geradas pelo `enable` e podem ficar fora do git, como neste repositório (`.claude/skills/aifw-workflow/` e `.claude/agents/aifw-*.md` no `.gitignore`): versionadas, o rodapé `aifw-sha256` conflita a cada versão nova. Quem clonar roda `aifw claude enable` para gerá-las; `aifw claude check` acusa a cópia que falta ou difere do template atual, em cada um dos cinco arquivos da skill. `.claude/settings.local.json` é local e não se versiona.

Para desabilitar, rode `aifw claude disable` no seu terminal (ADR-0077). É comando da pessoa: como as aprovações, a CLI recusa no shell do agente, pede que você digite o id do projeto, e o hook o nega ao agente. Ele:

- tira de `.claude/settings.json` os hooks do AIFW em todos os eventos e mantém os seus;
- apaga os cinco arquivos da skill `aifw-workflow` (e a pasta `references/` vazia) e os subagentes `aifw-*` que ainda conferem com o carimbo; uma cópia que você editou fica e é listada em `kept`;
- remove `ANTHROPIC_BASE_URL` e `ENABLE_TOOL_SEARCH` do `env` de `.claude/settings.local.json`, quando têm os valores do AIFW (veja [Headroom](#headroom-ligado-por-padrão)).

Não mexe em `aifw.yaml`, `.aifw/`, nas linhas do `.gitignore`, nas cópias `.bak` nem nos git hooks do graphify: para tirar esses, rode `graphify hook uninstall` (veja abaixo). Abra uma nova sessão depois. `aifw claude enable` restaura tudo.

Para não usar o graphify, rode `aifw claude enable --no-graphify`: vale só para aquela execução, e rodar o `enable` de novo sem a opção liga o graphify. Para desfazer o que já foi instalado, rode `graphify hook uninstall` (remove os hooks, o merge driver e a linha do `.gitattributes`) e apague `graphify-out/` e a linha do `.gitignore`. Com `core.hooksPath` definido, o `enable` não instala os hooks do graphify.

## Headroom (ligado por padrão)

O [headroom](https://github.com/chopratejas/headroom) é um proxy local que comprime o contexto das chamadas à API. `headroom wrap claude` só vale para o `claude` aberto no terminal, não para o app desktop; `aifw claude enable --headroom on` grava no projeto o que o app lê.

1. Instale o headroom: `uv tool install --python 3.13 "headroom-ai[all]"`.
2. Deixe o proxy rodando: `headroom proxy --port 8787` (ou o `headroom install apply` da ferramenta).
3. `aifw claude enable` (ou `--headroom on`) grava `ANTHROPIC_BASE_URL=http://127.0.0.1:8787` e `ENABLE_TOOL_SEARCH=true` no `env` de `.claude/settings.local.json` (local, no `.gitignore`), só com o `headroom` no PATH, o proxy respondendo em `/health` e sem outro valor de `ANTHROPIC_BASE_URL` ou `ENABLE_TOOL_SEARCH` no arquivo; caso contrário nada é gravado e o resultado (`headroom`) diz o motivo. Abra uma nova sessão depois.
4. `aifw claude enable --headroom off` remove as duas chaves (só com os valores do AIFW). O próximo `aifw claude enable` sem a opção liga de novo, então passe `--headroom off` sempre que quiser mantê-lo desligado.

Risco: com o headroom ligado e o proxy parado, toda chamada do Claude Code no projeto falha. `aifw claude check` avisa nesse caso. Porta fixa 8787. Decisão: [ADR-0066](decisions/ADR-0066-headroom-proxy.md) e [ADR-0070](decisions/ADR-0070-headroom-default-on.md).

## Multica (`spec.multica`)

Bloco opcional do `aifw.yaml` que liga as regras de trabalho com a Multica descritas na skill `aifw-workflow` (ADR-0071). Sem ele, a skill não exige a leitura de `multica.md` e o hook não nega `gh pr create`.

```yaml
spec:
  multica:
    workspace: meu-workspace
    project: MEU-PROJETO
    mergerAgentId: 00000000-0000-0000-0000-000000000001
    conflictAgentId: 00000000-0000-0000-0000-000000000002
    cli: ~/.multica/bin/multica.exe   # opcional, padrão `multica`
```

`workspace`, `project`, `mergerAgentId` e `conflictAgentId` são obrigatórios; o schema só confere o formato, não se o id existe. Decisão: [ADR-0071](decisions/ADR-0071-project-work-rules.md).

## O que os hooks fazem

| Evento | Ação |
| --- | --- |
| PreToolUse | cobre Bash, PowerShell, Monitor, edições, Read, Grep, Glob, web, subagentes e MCP; aplica permissões, impasses, arquivos de controle, MCP, delegação, classificação dos dados (detalhes abaixo); `Monitor` segue as regras de shell do Bash; se o `aifw-hook` não puder rodar, a ação é bloqueada (`onFailure: block`); um erro dentro do hook vira pedido de confirmação com o erro (ADR-0074) |
| PostToolUse | registra comandos e edições em `.aifw/runs/<sessão>.jsonl`, em segundo plano (os comandos do `Monitor` não); `aifw init` e `aifw claude enable` colocam `.aifw/runs/` e `.aifw/assessments/` no `.gitignore` |
| PostToolUseFailure | registra a falha; se o mesmo comando de teste falhar duas vezes sem impasse aberto, sugere `aifw impasse open` |
| Stop | é um aviso, não uma trava: o Claude Code repassa o bloqueio uma vez por resposta. Impede concluir com código alterado depois da última verificação bem-sucedida, uma vez por resposta. Compara o estado do git, então pega edições feitas por qualquer caminho (scripts, `sed -i`, geradores), inclusive código commitado depois da verificação e em projeto numa subpasta do repositório. Não cobra testes enquanto o plano espera a resposta da pessoa. Só conta como verificação o próprio executor de testes ou `aifw validate`, não um `echo pytest`. Se o agente parar de novo sem verificar, o AIFW registra o ocorrido e `aifw runs show` (gate `session-conformance`) reprova a sessão |
| UserPromptSubmit | roda antes do agente ler a mensagem. Se uma mudança aguarda aprovação (`aifw spec request-approval`), registra a resposta da pessoa como aprovação (veja Aprovações). Com o recurso `tasks` ligado, avalia cada pedido e entrega o caminho de execução (ADR-0036, ADR-0037); se o serviço falhar, só avisa. Mensagens automáticas, como relatórios de subagentes e avisos de outras sessões, e comandos de barra, como `/model`, não aprovam nem cancelam o pedido; o avaliador também os ignora (ADR-0044). Em uma thread do Claude Projects ou no Remote Control, a mensagem da pessoa chega dentro de um envelope (`<wake>` com `from="human" trust="principal"`, ou as mensagens `<cited author="user">` de um relay do coordenador, só as enviadas depois do pedido de aprovação); o hook extrai o texto e o trata como a mensagem da pessoa. Mensagens de outros agentes e o texto do próprio coordenador nunca aprovam (ADR-0048). Para avaliar (nunca para aprovar), o hook lê a tarefa de um envelope mesmo sem pedido pendente: a mensagem humana do wake ou, num relay do coordenador, as `<cited author="user">` e a `<note>`, sem `<session-context>`. O veredito (ou o aviso de indisponível) fica em `.aifw/runs/verdicts/<sessão>.json`, assim como o de um `aifw change assess` bem-sucedido rodado pela sessão principal. Um wake cujo `sent-at` é anterior ao pedido de aprovação não aprova nem cancela o pedido (ADR-0053) |
| SessionStart | informa intake incompleto, mudanças ativas e impasses abertos; guarda o estado inicial do git (compactação e retomada não o regravam) e apaga registros de sessão e vereditos (`.aifw/runs/verdicts/`) com mais de 30 dias |

Como o PreToolUse bloqueia quando falha, quem clonar um projeto habilitado precisa instalar o AIFW antes de usar o Claude Code nele. `aifw claude check` mostra o que falta: hooks, skill do projeto, `aifw-hook` no PATH, comando `/aifw` e skills obrigatórias. Também avisa quando restar um subagente aposentado em `.claude/agents/` (ADR-0048); `aifw claude enable` o remove. Um hook antigo, como o matcher do PreToolUse sem `Monitor`, aparece como desatualizado: rode `aifw claude enable` de novo. Nos eventos fora do PreToolUse, um erro dentro do hook fica no log da sessão como `HookError`.

### Claude Projects

O coordenador de um Claude Project não carrega o AIFW, então suas regras vêm das instruções do projeto. `aifw claude projects` imprime o texto padrão para colar nelas (coordenador só despacha threads; aprovação sempre dentro da thread; com `spec.multica` o Merger mergeia, exceto L3 CRITICAL, senão o merge é do usuário; Auto-fix ligado em todo PR aberto). Edite o texto se o projeto precisar de algo a mais.

### PreToolUse

`aifw-hook` aplica `.aifw/permissions.yaml` e os impasses abertos a cada ação do Claude Code. Ele nunca aprova sozinho: quando o AIFW não tem objeção, as regras de permissão do próprio Claude Code continuam valendo. Ele retorna:

- `deny` quando a política diz `denied`, quando um impasse congela edições e comandos destrutivos, para leitura de arquivos que costumam guardar segredos (`.env`, `*.pem`, `*.key`, `id_rsa`) pela ferramenta Read ou por um comando que mostra o conteúdo (`cat`, `grep`, `git diff`...), para publicação com dados `confidential` ou `restricted`, ou para comandos de aprovação, que só rodam no terminal da pessoa (veja Aprovações);
- `ask` quando a política exige aprovação humana, para um comando que só cita um arquivo de segredo sem mostrar o conteúdo (`echo .env >> .gitignore`, `cp .env.example .env`, `source .env`), para escrita em serviço fora da allowlist (leitura fora dela não pede, salvo dados `confidential` ou `restricted`, que negam), para publicação de pacote, para comandos que o hook não consegue ler (exceto com `opaqueCode: allow`), para comandos de shell durante um impasse `OPEN`, para excluir arquivo do AIFW (`rm`, `Remove-Item`, `del`, `git rm`, `find -delete`, recursivos ou não, sobre `aifw.yaml`, qualquer coisa em `.aifw/`, `.claude/skills/aifw-*`, `.claude/agents/aifw-*` ou uma pasta que os contenha (excluir `.claude/settings*` é negado, por ser núcleo fixo), como `.`, `.claude` e a raiz do projeto; um alvo com glob ou variável só pede se o texto citar um desses caminhos) e para instalar algo. Excluir qualquer outro arquivo do projeto (`rm -rf build`, `git clean -fd`, `git reset --hard`, `git branch -D`) não pede (ADR-0056). Arquivos de controle não pedem mais: editar `aifw.yaml`, Charter, permissões, gates, specs aceitas, a skill e os subagentes do AIFW ou os `paths` do `tasks.yaml` roda sem confirmação, e o commit com eles alterados também. O núcleo fixo (`.git/`, `.husky/`, `change.yaml`, `approval.md`, `.aifw/runs/`, `.aifw/impasses/`, `.claude/settings*`, `evidence/validation.json`) é negado sem perguntar: a pessoa edita esses arquivos, não o agente. Num worktree, o arquivo `.git` e a pasta `.git` do checkout principal contam como `.git/` (ADR-0077). O nome casa pelo caminho inteiro (`exchange.yaml` não é `change.yaml`), e nas ferramentas de edição `change.yaml` e `approval.md` só contam sob `.aifw/changes/`; no shell, o nome com uma pasta fora de `.aifw` antes dele (um `approval.md` numa pasta de documentação) não conta, e o nome sem pasta (`find -name change.yaml`, `> approval.md`) continua contando (ADR-0074). Só a escrita real conta: um nome do núcleo fixo citado numa leitura, no corpo de um heredoc ou num `git add`/`commit` não nega; numa leitura com redirecionamento só o destino conta, e o pipeline inteiro conta quando um trecho que escreve recebe a entrada do pipe (não é o primeiro), salvo tee/Out-File/Set-Content/Add-Content/Tee-Object com caminho explícito (ADR-0054, ADR-0056);
- `ask` também quando a política não pode ser lida, para que a falha chegue ao humano em vez de liberar a ação.

Para saber por que o hook nega ou pergunta, rode `aifw hook explain --command "<comando>"` (ou `--file <caminho>` para uma edição, ou `--input <payload.json>`): mostra a decisão, os motivos e o tipo de cada parte do comando, sem executá-lo nem gravar no log. Qualquer um roda, inclusive o agente. Não avalia as regras de sessão (orquestração, delegação e pedido de aprovação pendente), então numa sessão a decisão real pode ser mais restrita (ADR-0077).

Controles adicionais:

- **Serviços externos:** a allowlist vem de `spec.externalAllowlist` em `aifw.yaml`. Com `externalServices.writes: allowlist` (ADR-0037), escrever num serviço dela (um `POST` para a API do projeto, por exemplo) roda sem perguntar; fora dela, pede confirmação. O agente pergunta uma vez antes de incluir um domínio novo na lista. Com `externalServices.writes: denied`, toda escrita externa é negada, na allowlist ou fora dela; abrir, comentar, revisar ou fechar PR e issue no GitHub (`gh`, `gh api`, `curl`) também é negado, mesmo com `remoteMutation: branches`; só a leitura passa (ADR-0080). Com `human-approval` e `allowlist`, PR e comentário seguem a regra de `remoteMutation`. Com `dataClassification: confidential`, leitura de serviço fora dela é negada; com `restricted`, escrita externa também é negada. Um valor de `dataClassification` fora de `public`, `internal`, `confidential` e `restricted` vale como `restricted`, e o motivo cita o valor lido (ADR-0077).
- **MCP:** `mcpServers.deny` e `mcpServers.ask` em `.aifw/permissions.yaml` listam servidores (o trecho entre `mcp__` e `__` no nome da ferramenta). Servidores fora das listas seguem as regras do Claude Code.
- **Plano aprovado:** enquanto houver uma mudança aprovada ativa, editar pelas ferramentas de edição um arquivo do projeto fora dos `paths` do `tasks.yaml` dela roda sem confirmação por padrão (`changeScope: allow`, ADR-0056); com `changeScope: ask` no `permissions.yaml` pede confirmação, citando a mudança (ADR-0039). Um path casa com o arquivo, com tudo dentro de uma pasta ou com um padrão (`templates/*.md`); a pasta `.aifw/changes/active/` fica livre, e com `ask` os `paths` do `tasks.yaml` aprovado só mudam com confirmação (trocar o `status` de uma tarefa não pede, ADR-0041). Comandos de shell que escrevem não entram na regra. `changeScope: off` desliga a regra.
- **Orquestração:** com uma mudança aprovada ativa, a sessão principal não edita arquivos do projeto: o hook nega Edit, Write, MultiEdit e NotebookEdit sem `agent_id` no payload e manda delegar pela cascata (`aifw-quick` ou `aifw-executor`, ADR-0040 e ADR-0048). Subagentes (payload com `agent_id`), a pasta `.aifw/changes/active/` e arquivos fora do projeto seguem livres, assim como os caminhos de `orchestration.sessionPaths` no `permissions.yaml` (mesmo casamento do plano aprovado: arquivo, pasta ou padrão). `orchestration.mode: off` desliga a regra; o padrão é `required`. Uma mudança aprovada com o `tasks.yaml` ilegível continua valendo, com plano vazio, para esta regra e para a do plano aprovado (ADR-0077).
- **Delegação e veredito (ADR-0053):** com o recurso `tasks` ligado, uma chamada `Agent` ou `Task` da sessão principal (sem `agent_type` no payload) a `aifw-quick`, `aifw-executor` ou com `model` é negada quando a sessão não tem veredito do avaliador (a negação manda rodar `aifw change assess --task "<tarefa>" --diff` e delegar de novo) ou quando fica abaixo da cascata do veredito: `aifw-quick` (1) < `aifw-executor` (2) < modelo do topo (3: `model: opus` ou superior, como `fable`; um modelo que o ranking não conhece conta como topo), com o `model` passado valendo sobre o tipo. L1 FAST e L1 SAFE exigem 1, L3 CRITICAL exige 3, o resto exige 2; subir é permitido, descer nunca. Revisores e busca (`aifw-explorer`, `aifw-security`, `aifw-adversary`, `aifw-tester`, `aifw-qa`, `Explore`), tipos sem nível conhecido e sem `model` e o avaliador indisponível não são barrados: todo `aifw change assess` da sessão principal (o próprio comando no início da linha, não um `grep` ou mensagem de commit que o cite) grava o veredito, uma falha ou `status: unavailable` grava `unavailable`, e um sucesso sem JSON (`--help`) mantém o veredito anterior. O hook de pedidos só sobe o veredito dentro da sessão: cada eixo fica com o maior, o avaliador indisponível não apaga o gravado e a resposta que aprova um plano não é avaliada (ADR-0074); sem veredito, a negação só vale se o avaliador puder responder (modo, recurso, allowlist, classificação e `OPENROUTER_API_KEY`).
- **Leitura dos arquivos de apoio (ADR-0079):** o hook nega o passo cujo arquivo de `.claude/skills/aifw-workflow/references/` quem o executa, a sessão principal ou um subagente, não leu inteiro com a ferramenta Read (sem `offset` nem `limit`): chamar um revisor (`aifw-security`, `aifw-adversary`, `aifw-tester`, `aifw-qa`) exige `revisao.md`; `aifw spec new`, `request-approval` e `archive` exigem `mudancas.md`; `gh pr create` exige `multica.md`, só com `spec.multica` no `aifw.yaml`; `aifw impasse open` exige `intake-impasse.md`. Os comandos são lidos como o hook lê o shell, comando a comando: valem `GH_PROMPT_DISABLED=1 gh pr create`, `timeout 60 gh pr create`, `uv run aifw spec archive`, `if ...; then ...`, `$(...)` e caminho ou `.exe` no programa; citar o comando numa busca, numa mensagem de commit ou num heredoc, e pedir a ajuda (`--help`, `-h`), não valem; logo depois de outra opção (`--title -h`), `-h` é valor dela e o passo continua exigindo a leitura. Nos demais casos (implementar, validar ou concluir uma mudança, qualquer `aifw impasse`, intake, adoção) o índice do `SKILL.md` manda ler `mudancas.md` ou `intake-impasse.md`, e a leitura é obrigação do agente, sem trava no hook. A leitura vale só para quem a fez e é gravada no log da sessão; volta a ser exigida depois de um `SessionStart` com `source` `compact` ou `clear`, não com `resume`. Se o arquivo não existir, o motivo manda rodar `aifw claude enable`. O hook prova que o arquivo foi aberto, não que foi seguido; intake, adoção e PR aberto por outra via que não `gh pr create` não têm essa trava.
- **Subagentes:** os hooks valem dentro deles, então nenhum subagente local passa do teto do agente pai. O modelo segue a tabela de modelos da skill e os subagentes por papel (ADR-0037, ADR-0038); com o avaliador ativo, subir acima da cascata do veredito é permitido e descer é negado pelo guarda de delegação (ADR-0053). O hook reconhece o subagente pelo `agent_type` da chamada: aos revisores `aifw-security`, `aifw-adversary`, `aifw-tester` e `aifw-qa` ele nega editar arquivos do projeto além do `independent-review.md` da mudança (o `aifw-tester` também grava prints em `evidence/screens/` da mudança) e rodar comando que escreve, commita ou muda o repositório; leitura, testes, `aifw`, código opaco e arquivos fora do projeto seguem. O `agy -p ... --mode plan` (Antigravity CLI em modo plano) conta como leitura externa; o `agy` sem `--mode plan` é negado a um revisor (ADR-0069). Delegar a uma sessão na nuvem (`isolation: remote`) pede confirmação, porque ela roda fora destes hooks.

O hook lê o comando como um shell leria: respeita aspas, separa as partes ligadas por `&&`, `;` e `|`, ignora as opções globais do git (`git -C . push` é um push) e analisa o conteúdo de `bash -c "..."`. Texto entre aspas não conta como comando, então `grep "git push" notas.txt` é só uma leitura. `cmd /c` e `powershell -Command` são analisados até o fim da linha, assim como o conteúdo de `$(...)`, crases e blocos `{ }`. Programa vindo de variável (`$G push`), `Invoke-Command` e blocos do PowerShell pedem confirmação. `printenv`, `env`, `set` e `env:` contam como leitura de segredo. Código que o hook não consegue ler pede confirmação, a menos que `permissions.yaml` tenha `opaqueCode: allow` (ADR-0025): `eval`, `Start-Process`, `xargs`, comandos codificados, texto enviado para um shell por pipe, subcomandos desconhecidos do git (que podem ser aliases) e programas que dirigem um terminal falso (`expect`, `unbuffer`, `socat`, `winpty`, `script` sem comando). O comando de `script -c` é analisado. Em `python -c` e `node -e`, o hook lê o código: cálculo e leitura passam, escrita em arquivo conta como escrita, rede como escrita externa, e executar outros programas (`subprocess`, `child_process`, `eval`) pede confirmação; Perl e Ruby sempre pedem. O conteúdo de blocos `{ }` é analisado como comando comum. No PowerShell, `Select-Object`, `Select-String`, `Format-*`, `Out-String`, `Measure-Object`, `Sort-Object`, `Where-Object`, `Write-Output`, `Write-Host`, `ConvertTo-Json`, `ConvertFrom-Json` e um literal de string solto numa linha são leitura (ADR-0056). Publicação (`npm publish`, `docker push`, `twine upload`, `uv publish`, `poetry publish`, `dotnet nuget push`, `gh release create`, `gh gist create`, `gradle publish`, `mvn deploy` e afins) sempre pede confirmação, mesmo com o registro ou o GitHub na allowlist, e é negada com dados `confidential` ou `restricted`. Acesso remoto (`ssh`, `scp`, `rsync`, `Invoke-Command -ComputerName`) é escrita externa, que fora da allowlist pede confirmação (é negada com dados `restricted`); com o nome do host (sem usuário, porta ou caminho) em `spec.externalAllowlist`, `ssh`, `scp` e `rsync` são escrita nesse serviço e rodam sem perguntar com `externalServices.writes: allowlist` (ADR-0072); isso vale para qualquer nome da allowlist (um alias `github` no `~/.ssh/config` seria liberado), e rsync com `--remove-source-files`, `--log-file` ou `--write-batch`, todo `sftp` e `ssh -E` continuam pedindo; instalação de pacote, programa ou projeto novo (`pip install`, `npm install`, `uv add`, `uv tool install`, `npx`, `uvx`, `winget`, `choco`, `brew`, `npm create`, `git clone`, `gh repo clone`, `gh gist clone`, `gh extension install`, `gh skill install`) sempre pede confirmação, mesmo com o serviço na allowlist, exceto pacotes listados em `trustedPackages` no `permissions.yaml`, como o `ctx7`; `uv sync`, que só instala o que o `uv.lock` já fixou, é liberado. Criar ou reescrever commits (`git commit`, `merge`, `rebase`, `cherry-pick`, `revert`, `am`) também pede confirmação (ADR-0025), a menos que `permissions.yaml` tenha `commits: allow` (ADR-0030); o commit misto pede confirmação junto de leitura ou escrita externa não liberada ou de segredo; junto de escrita local ou de código que o hook não lê (redirecionamento, `rm`, script, `eval`, programa desconhecido) é negado com `commits: allow`, com a orientação de rodar o commit em chamada própria (ADR-0078), e o commit assinado (`git commit -S`) é um commit comum (ADR-0076); leituras do `gh`, escritas de PR e issue (`gh pr create`), `git push` e `ruff check` sem `--fix` na mesma linha não tornam o commit misto, mas as demais escritas externas (`gh run rerun`, `gh label create`) tornam (ADR-0072, ADR-0082), e arquivos de controle alterados não entram mais nessa conta (ADR-0056). A aprovação de mudança não depende de assinatura (ADR-0037). Com `remoteMutation: branches` (ADR-0037), push para uma branch de trabalho, PR e comentário em PR rodam sem perguntar (PR e comentário, não com `externalServices.writes: denied`, ADR-0080), mesmo sem `github` em `spec.externalAllowlist` (com dados `confidential`, o GitHub precisa estar na allowlist; com `restricted`, escrita externa é sempre negada); pedem confirmação:
- push para a branch padrão, que é a do `refs/remotes/<remoto>/HEAD`; sem ela (remoto por URL ou adicionado à mão), todo push pede, e `git remote set-head origin --auto` resolve;
- push sem destino quando a configuração o leva à branch padrão (`remote.*.push`, `push.default=matching`, upstream na branch padrão) ou saindo dela;
- padrões (`refs/heads/*`), `--all`, `--branches`, `--mirror`, `--prune`, tags (`--tags`, `v1.0`, `refs/tags/...`, `tag v1.0`) e `git -c ... push`;
- force push (inclusive `-fu`), `git send-pack`, apagar branch remota, `gh pr merge` e escritas na API do GitHub (`gh api`, `curl api.github.com`) fora de PR, issue, revisão e comentário;
- qualquer comando do `gh` que o hook não conhece como leitura ou como escrita liberada, inclusive alias e extensão: `gh secret set`, `gh variable set`, `gh ssh-key add`, `gh gpg-key add`, `gh run delete`, `gh cache delete`, `gh project`, `gh codespace`, `gh agent-task`, `gh copilot`, `gh alias`, `gh config set` e `gh auth login` (ADR-0082).

Só roda como leitura o que o hook conhece como leitura no `gh` (ADR-0082): `search`, `status`, `browse`, `co`, `completion`, `help`, `version`, `licenses`, `--help` ou `-h` no fim do comando, só quando antes dele há apenas nomes de comando (uma opção, mesmo escondida em `$(...)` ou `{-t,}`, pode tomá-lo como valor: `gh pr merge --help` passa, `gh pr merge 1 --help` e `gh pr merge 1 --squash --subject --help` pedem), um grupo sem subcomando (`gh gist`), que só mostram ajuda, e os subcomandos `list`, `ls`, `view`, `watch`, `get`, `check`, `verify`, `search`, `download`, `logs`, `status` e afins de um grupo embutido do gh (`gh gist list`, `gh secret list`, `gh run view`). O `-R`/`--repo` em qualquer posição não muda a decisão (`gh -R o/r pr merge 1` pede), e `gh auth token`, `gh auth status -t` ou `--show-token` (com qualquer valor) e `gh config get` de uma chave com `token` (`oauth_token`) são negados como leitura de segredo. `gh gist create`, `new` e `edit` contam como publicação (sempre pedem e são negados com dados `confidential` ou `restricted`); `gh run rerun` e `cancel`, `gh label create` e `edit` e `gh discussion create`, `comment` e `edit` (com `gh discussion comment --delete`, que apaga, pedindo como as demais exclusões) são escrita externa no GitHub e seguem `externalServices.writes`: rodam com `github` na allowlist, pedem sem ela e são negados com `denied`. O alias que o hook não conhece pede confirmação. A opção colada ao valor ou agrupada (`curl -dx`, `curl -sXPOST`, `gh api -fk=v`, `wget --method=POST`, `Invoke-RestMethod -Method:Post`) tem a decisão da forma separada.

Python embutido (`python -c`, heredoc, arquivo lido) é lido com `ast` (ADR-0083): `socket`, `requests` e as demais bibliotecas de rede só contam como acesso externo quando o código as importa ou usa, não em texto ou comentário. Código que o `ast` não lê, , que roda programas (`subprocess`, `importlib`, `exec`, `eval`) ou que roda código recebido em string (`timeit`, `cProfile`, `runpy`, `.evaluate(`) é avaliado pelo texto inteiro; o JavaScript também.

Rodar o `aifw-hook` ou `python -m aifw.hooks` à mão, abrir outra sessão com `claude -p` (exceto `claude -p --chrome` sem flags que reusam a sessão ou desligam a governança, como `--resume`, `--bare`, `--safe-mode`, `--restricted`, `CLAUDE_CODE_SIMPLE` e `--permission-mode`, ADR-0063), ou código que monta uma mensagem `UserPromptSubmit` é negado: seria o agente respondendo no lugar da pessoa. Para liberar acesso remoto, inclua `remote-host` em `spec.externalAllowlist`. A allowlist casa por domínio, não por pedaço do nome: `github` vale para `github.com`, `githubusercontent.com` e `githubassets.com`, nunca para `github.attacker.example`. Um nome com ponto é o próprio domínio; outros nomes são definidos em `serviceDomains` no `permissions.yaml`. Em `python publicar.py` ou `node script.js`, o hook lê o arquivo do script com as mesmas regras do código inline. O código rodado de forma indireta também é lido (ADR-0034):
- scripts de shell, PowerShell e `.bat` (`bash x.sh`, o próprio `x.sh` executado pelo caminho, `source x.sh`, `pwsh -File x.ps1`, `cmd /c call x.bat`) são analisados como comandos, e os scripts que eles chamam também;
- `uv run x.py`, `x.py` executado pelo caminho, `python x` (sem extensão) e módulos do projeto em `python -m <módulo>`;
- os scripts do `package.json` rodados por `npm`, `pnpm`, `yarn` ou `bun` (`run X`, `test`, `start`, `yarn X`, `bun X`, `npm version`), com `preX` e `postX`, inclusive com `--prefix`;
- os comandos do `Makefile` rodados por `make`: as receitas dos alvos pedidos e de seus pré-requisitos, comandos depois de `;`, `$(shell ...)` e `!=`, com as variáveis expandidas;
- `git config`, `git -c` e `git --config-env` com uma configuração que faz o git rodar outro programa (`alias.*`, `core.hooksPath`, `core.sshCommand`, `diff.external`, `hook.*`, `credential.*`, `filter.*` e afins) pedem confirmação. A leitura (`--get`, `--list`) continua livre.

O hook falha fechado: pede confirmação, como código que ele não lê, para:
- arquivo do projeto executado em Perl ou Ruby, binário, ou sem linguagem reconhecível pela extensão ou pelo `#!`;
- script que ainda não existe, ou que outra parte do mesmo comando altera (`printf ... > x.sh && bash x.sh`), porque o hook lê o arquivo antes de o comando rodar;
- código vindo da entrada padrão (`echo ... | python -`), `env -S` e `package.json` que não se lê;
- Makefile com `include`, `define`, `SHELL` ou funções como `eval` e `call`;
- variáveis que fazem um programa executar outro, na linha ou em `export` (`GIT_SSH_COMMAND`, `GIT_CONFIG_*`, `NODE_OPTIONS`, `BASH_ENV`, `npm_config_*`), `--script-shell` ou `script-shell` no `.npmrc`, e `make SHELL=`, `--eval` ou `-e`. Módulos de `node -r ./x.js` são lidos.

Ferramentas em `.venv/`, `node_modules/` e `.tox/` e programas fora da pasta do projeto rodam sem leitura. Um wrapper de teste (`./gradlew test`) só roda sem leitura quando está no git e inalterado. Scripts do PowerShell que usam variáveis (`$x = ...`) quase sempre pedem confirmação.

O hook protege contra erros do agente e caminhos óbvios, não é um sandbox contra um agente determinado a contorná-lo: a contenção de verdade é o sandbox do sistema operacional do Claude Code (ADR-0034). Continuam invisíveis, como risco aceito:
- o código de teste que os executores de teste rodam;
- os módulos que um script importa;
- scripts rodados depois de um `cd`;
- variáveis de ambiente exportadas antes (`GIT_SSH_COMMAND`, `export CC=...`).

Consulte o [ADR-0019](decisions/ADR-0019-hook-hardening.md) e o [ADR-0034](decisions/ADR-0034-hook-indirect-code.md).

### Aprovações

Mudanças L2 e L3 são aprovadas no chat (ADR-0037, ADR-0044). O agente apresenta o plano e roda `aifw spec request-approval <id>`. Na mensagem seguinte da pessoa, o hook `UserPromptSubmit` decide:
- uma resposta feita inteira de aprovação aprova a mudança inteira: "sim", "aprovo", "aprovado", "ok", "bora", "fechado", "pode", "pode seguir" e afins, com cortesia ("Perfeito,", "Beleza,", "valeu") ou "não tenho objeções" e pontuação. Qualquer outro texto não aprova, mesmo depois de um "sim" ("Aprovo, só adiciona mais uma coisa"), e "?" nunca aprova (ADR-0074). O hook grava `approval.md` com a mensagem citada e a identidade `human:<git config user.name>`, com hífen no lugar do espaço;
- qualquer outra resposta cancela o pedido, e o hook avisa o agente para ajustar o plano e pedir de novo;
- um comando de barra (`/model`, `/ponytail:ponytail ultra`) ou uma mensagem automática não aprova nem cancela: o pedido continua pendente, e um "sim" seguinte ainda aprova. Uma resposta que começa com "/" ("/sim") também não aprova; para aprovar, digite "sim" (ADR-0044);
- em uma thread do Claude Projects, o plano e cada pedido de confirmação sobem primeiro como card de decisão do projeto, que aparece no chat principal (ADR-0049). A opção recomendada começa com "Sim, aprovar" e a outra com "Não, ajustar"; o toque chega como `Chose "<opção>" on the decision card asking "<pergunta>"` e o hook lê só a opção: "Sim, aprovar ..." aprova, salvo com "?" ou quando o resto segura algo ("mas", "espera", "só depois", "não"), e o resto segue as regras acima. Quando reconhece o envelope do projeto, o hook lembra essa regra ao agente. Sem a ferramenta de card (thread do Remote Control, cujo relay chega como `<project_claude_message>`), o pedido é feito no chat da thread; um "sim" repassado pelo coordenador só vale com a mensagem da pessoa citada pelo servidor, e uma mensagem repassada que não seja "sim" não cancela o pedido (ADR-0051);
- com dois pedidos pendentes, nenhum é aprovado;
- só conta o pedido feito na mesma sessão do chat: o hook anota em `.aifw/runs/approvals/<id>.session` a sessão que rodou o comando; uma resposta em outra sessão não o aprova nem o cancela, e o hook avisa quando ela aprovaria;
- enquanto o pedido espera, o agente daquela sessão fica congelado: o hook nega qualquer ferramenta até a resposta ao plano, menos as que só falam com a pessoa (`mcp__hearthbot__*`, `AskUserQuestion`, `mcp__claude-code-remote__send_message`, ADR-0056); uma mensagem automática ou um comando de barra não o destrava. Aprovar no terminal (`aifw spec approve`) apaga o pedido e destrava a sessão.

O agente não consegue escrever `approval.md` nem o `change.yaml` sem confirmação, e mensagens automáticas e comandos de barra não contam. Isso protege contra erro do agente, não contra um agente decidido a forjar a aprovação (ADR-0034, ADR-0037, ADR-0044). Depois de aprovada, a mudança não pede novas aprovações, salvo as ações que já pedem confirmação por conta própria.

Os outros comandos de aprovação (`intake approve`, `adopt approve`, `spec approve`, `impasse decide`, `assess verdict`) e os comandos da pessoa `claude disable` e `impasse close` (ADR-0077) só funcionam no terminal dela:

- o CLI recusa quando roda no shell do agente: sem janela de console no Windows, sem `/dev/tty` nos outros sistemas, ou com `CLAUDECODE=1`; a recusa sai com código 2 (`APPROVAL_REQUIRED`). No Windows, rode no PowerShell ou no Windows Terminal: a janela do Git Bash não serve;
- antes de gravar, pede que a pessoa digite o id do projeto.

O agente mostra o comando, e você o roda no seu terminal; no app desktop, serve o painel Terminal.

Commit assinado não é prova de aprovação: `approvals.requireSignedCommit` em `.aifw/permissions.yaml` é aceita por compatibilidade e ignorada (ADR-0076). Decisões de arquitetura são registros: o AIFW não as usa para liberar nenhuma ação.

### Caminhos protegidos

`protectedPaths` no `permissions.yaml` lista pastas ou arquivos que o hook trata como protegidos; cada alteração pede confirmação. No repositório do próprio AIFW, `python/aifw/` deixou de ser protegido em 2026-10-18 (ADR-0025): as mudanças nesse código ficam registradas nos commits, que a pessoa revisa.

### Projeto clonado sem o AIFW

Se o `aifw-hook` não estiver instalado, o hook de antes de cada ação bloqueia e explica como instalar. O de início de sessão avisa o Claude, que repassa a instrução. Os demais hooks ficam em silêncio. No Windows, os hooks rodam no Git Bash, que vem com o Git. Nas checagens de arquivo, o hook lê `/c/...` como `C:/...` e `/tmp/...` no diretório temporário do sistema, que pode não ser o `/tmp` montado pelo seu Git Bash (ADR-0077).

## Skills auxiliares

A skill `aifw-workflow` delega duas etapas a skills do host ([ADR-0013](decisions/ADR-0013-skill-delegation.md)):

- `grilling` (ou `grill-me`) conduz a entrevista do intake;
- `code-review` revisa o diff, contra os padrões documentados do repositório e a lista de smells da skill.

Sem essas skills instaladas, o agente segue o mesmo método manualmente.

## Modelos

O Claude Code não troca o modelo da sessão por comando do AIFW. O avaliador de tarefas escolhe o caminho (complexidade e nível), e a skill delega a subagentes por papel, cujo modelo e esforço ficam na definição. Consulte [Roteamento](routing.md).

O `aifw claude enable` instala sete subagentes por papel (ADR-0038, ADR-0048, ADR-0069). O modelo e o esforço ficam na definição, então o agente delega pelo nome sem precisar lembrar de passá-los:

| Subagente | Modelo | Esforço | Papel |
| --- | --- | --- | --- |
| `aifw-explorer` | haiku | low | busca só de leitura no código |
| `aifw-quick` | haiku | low | executa tarefas simples, L1 FAST e L1 SAFE; `tools` limitada, sem `Agent` nem MCP (ADR-0083) |
| `aifw-executor` | sonnet | medium | trabalhador principal: a maioria das tarefas; `tools` limitada, sem `Agent` nem MCP (ADR-0083) |
| `aifw-security` | sonnet | high | invólucro do Neon: revisão de segurança do código, back e front |
| `aifw-adversary` | sonnet | high | invólucro do Neon: tenta provar que a mudança está errada |
| `aifw-tester` | sonnet | high | QA visual: sobe o app, testa as telas e grava prints |
| `aifw-qa` | sonnet | high | revisão: confere critérios, evidências e documentação |

O planejador e orquestrador é o agente principal da conversa. A classificação (ADR-0048) tem a complexidade da tarefa (L1, L2, L3) e o nível, que é o risco (FAST, SAFE, CRITICAL: baixo, médio, alto ou crítico). O agente principal só orquestra e planeja, nunca implementa:
- L1: sem etapa de planejamento; delega a tarefa inteira ao `aifw-quick` (FAST e SAFE) ou ao `aifw-executor` (CRITICAL). Revisão só por testes e gates.
- L2 FAST e L2 SAFE: sem etapa de planejamento; o `aifw-executor` planeja e executa a tarefa inteira (ADR-0055). L2 FAST tem só testes e gates; L2 SAFE, o `aifw-qa`.
- L2 CRITICAL e L3: o agente principal planeja e divide em tarefas; o `aifw-executor` executa, em L3 CRITICAL chamado com o modelo do topo (`model: opus` ou superior).
- Revisão: o `aifw-qa` revisa L2 SAFE, L2 CRITICAL e L3; o `aifw-adversary` roda antes dele em L2 CRITICAL, L3 SAFE e L3 CRITICAL. L2 SAFE e L3 FAST usam só o `aifw-qa`.
- Revisores por gatilho (ADR-0069): o contexto do avaliador acrescenta o `aifw-security` no nível CRITICAL ou com diff em código sensível (por caminho, como auth e palavras que começam com auth, menos `author`, `authors` e `authoring`, login, session, token, password, cookie, form, input, api, route, controller, sql, query, crypto, secret, http, fetch, permission, `python/aifw/hooks.py`, `hook_control.py`, `hook_roles.py`, `hook_session.py`, `shell.py`, `indirect.py` e `.aifw/permissions.yaml`, ou por conteúdo das linhas acrescentadas; docs nunca contam), e o `aifw-tester` com UI no diff (`.tsx`, `.jsx`, `.vue`, `.svelte`, `.astro`, `.html`, CSS, ou pastas `components/`, `pages/`, `views/`, `screens/`, `layouts/`). Ordem: `aifw-security` e `aifw-adversary` em paralelo, `aifw-tester`, `aifw-qa`; a lista "Revisores desta mudança" traz só os que a cascata da classe e os gatilhos pedem, então numa classe sem adversário o `aifw-security` roda sozinho na primeira rodada (ADR-0075).
- Neon (ADR-0069): o `aifw-security` e o `aifw-adversary` são invólucros em Sonnet que levam só o diff, a spec e os critérios ao modelo de `spec.review.externalModel` no `aifw.yaml` (padrão `gemini-4-neon-high`, o id do Neon High listado por `agy models`) por `agy -p ... --mode plan --output-format json`, conferem a prova de cada achado e registram modelo e `conversation_id` na seção. O pacote lista cada arquivo com caminho absoluto exato e proíbe comando, subagente e web; o `agy` roda com `timeout 600`, esperado em laços de até 165 s, e só a resposta vazia ganha nova tentativa (ADR-0078). Sem `agy`, sem login ou com `status` diferente de `SUCCESS`, devolvem `Neon indisponível` sem `Resultado:` e o agente principal os chama de novo com `model: opus` e a instrução "revise você mesmo".
- Merge (ADR-0069): com `spec.multica` no aifw.yaml, depois de abrir o PR, a sessão atribui a issue da Multica ao agente Merger ([instruções](merger.md)), que mergeia por `gh pr merge --squash` e comenta o porquê; o PR de uma mudança L3 CRITICAL fica com a pessoa; sem `spec.multica`, o merge é da pessoa.
- Subir de modelo é permitido; descer, nunca. `aifw-planner`, `aifw-lead`, `aifw-worker` e `aifw-senior` foram removidos, e `aifw claude enable` apaga as cópias instaladas (uma cópia editada vai para `.bak`).
- Perfil de revisão (ADR-0046): em L3 SAFE (a única combinação com adversário e nível abaixo de CRITICAL), o agente principal escreve no chat, antes de delegar e sem pedir aprovação, `Perfil de revisão: completo`, `interface` ou `texto`; a pessoa pode barrar. Em `interface` (só estilo, layout ou componente visual, sem lógica, dados nem autenticação) e `texto` (só docs, mensagens e comentários que pessoas leem; skill, subagente, política e spec ficam fora) chama-se só o `aifw-qa`, que confere primeiro se o diff cabe no perfil, faz também o eixo Spec e, em `interface`, usa as skills de front end que o agente principal nomear no brief. Se o diff não couber, o `aifw-qa` devolve sem `Resultado:` e o agente principal chama os dois revisores. O nível CRITICAL e a dúvida ficam em `completo`. O perfil não tem campo nem código: a linha no chat e a primeira linha da seção `## QA` o registram.
- A governança segue o risco: o nível CRITICAL pede o plano aprovado no chat, spec e ADR, e os revisores da tabela. Em L1 CRITICAL, sem etapa de planejamento, o agente principal escreve só um plano curto para a aprovação. Os níveis de impacto do resto do framework (`--level`, `change.yaml`) continuam significando risco (L0–L3).

O caminho do avaliador de tarefas já nomeia o subagente. Em L2 CRITICAL, L3 SAFE e L3 CRITICAL a revisão independente tem duas etapas, mais o `aifw-security` e o `aifw-tester` quando os gatilhos pedem (nos demais caminhos L2/L3 e no perfil leve de L3 SAFE, só o `aifw-qa` revisa e faz também o eixo Spec), que são os dois eixos do `code-review`, cada uma no próprio contexto: o `aifw-adversary` faz o eixo Spec e só reprova com um cenário concreto que falha, dentro da spec e do modelo de ameaça; sem achado provado, o `aifw-qa` faz o eixo Standards, confere a entrega e escreve o `Resultado:`. Nenhum dos dois tem a ferramenta `Agent`, então não lançam subagentes, que rodariam no modelo da sessão e fora da trava dos revisores. Depois de duas rodadas de correção, uma terceira reprovação para a revisão e leva o caso à pessoa. Sem pasta de mudança (mudanças de risco baixo ou médio não criam uma), não há `independent-review.md`: o agente principal avisa aos revisores que não há arquivo, eles devolvem a mesma seção (`## Security` / `## Adversário` / `## Tester` / `## QA`) e a linha `Resultado:` na resposta, e ele relata à pessoa. Passar `model` na chamada sobrepõe a definição, por isso a skill só o usa para subir de modelo.
