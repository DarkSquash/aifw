# Changelog

## Não lançado

### Adicionado

- Mapa do projeto no intake (ADR-0091, PRAC-54): o modelo `project-blueprint.md` tem sete seções (produto, funcionalidades e ordem de entrega, dados, tecnologia e arquitetura, padrões, integrações e publicação, riscos e dúvidas) e vira `docs/project-blueprint.md`. `intake status` traz a avaliação `project-blueprint` e `intake approve` exige todas as seções preenchidas, numa aprovação só para o Charter e o mapa; a entrevista cobre as sete áreas, e em projeto novo as skills não escrevem código do produto antes da aprovação. Atenção ao atualizar: intake completo volta a incompleto até ter o mapa (só aviso; ver `docs/migrations.md`); rode `aifw claude install` e `aifw claude enable`.
- Documentos do projeto no intake (ADR-0088, PRAC-53): o Charter ganha `documents` (lista de `{id, path}`: `c4`, `openapi`, `asyncapi`, `design-tokens`, `storybook`, `runbook`, `observability`; `[]` para nenhum). `intake status` pergunta enquanto a chave falta e mostra em `found` o que parece já existir, e o gate `project-documents` (`audit`, nos projetos novos e no profile python) avisa o que falta. Atenção ao atualizar: atualize o `aifw` antes de responder, porque uma versão antiga recusa o Charter com o campo; o intake de um projeto pronto volta a pedir essa resposta; projetos já criados acrescentam o gate à mão (ver `docs/migrations.md`); rode `aifw claude install` (o comando global `/aifw` mudou) e `aifw claude enable`.
- Atualização automática no Windows (ADR-0081, PRAC-36): `scripts/update-local.ps1 -Install` troca a instalação para `git+https://github.com/DarkSquash/aifw@main` e registra a tarefa `aifw-update` (a cada 10 min, sem janela), que faz `uv tool upgrade aifw-cli`, avança a pasta principal por fast-forward e roda `aifw claude enable` quando a `origin/main` muda e nenhuma sessão gravou registro nos últimos 15 min; em outra branch só a instalação é atualizada. Falha vai ao log (`%LOCALAPPDATA%\aifw\update.log`) e avisa uma vez por commit. Migração: rode o `-Install` uma vez; o comando só funciona no Windows.
- `spec.multica` no `aifw.yaml` (ADR-0071): a skill `aifw-workflow` e as instruções do Claude Projects trazem as regras de trabalho do projeto (issue em Em andamento e Em revisão, Merger, wakeup de conflito, idioma, push só por PR, lembrete pós-merge). Migração: um `aifw` instalado antigo recusa o `aifw.yaml` com `spec.multica` até rodar `uv tool install --force .` (ou atualizar a instalação).
- `aifw claude enable --headroom on|off` (ADR-0066): liga ou desliga, por projeto, o proxy local headroom gravando `ANTHROPIC_BASE_URL` e `ENABLE_TOOL_SEARCH` em `.claude/settings.local.json`, só com o `headroom` no PATH e o proxy respondendo em `/health`; sem a opção nada muda. `aifw claude check` avisa quando o headroom está ligado e o proxy não responde.

### Alterado

- O Merger move a issue na Multica (PRAC-65): Em revisão ao começar, Em andamento ao recusar (L3 CRITICAL e dúvida de nível ficam em Em revisão) e Concluída depois do merge confirmado; com trabalho pendente, volta para Em andamento, mesmo que a Multica a tenha concluído sozinha. Só instruções, sem código. Atenção ao atualizar: regrave na Multica as instruções do Merger.
- `make`, `gmake` e `mingw32-make` passam a ser julgados só pelo nome dos alvos, sem ler o Makefile (ADR-0094, PRAC-56; altera ADR-0034): pedem os alvos com `deploy` ou `publish` no nome, ou `destroy`, `release`, `push` ou `upload` como palavra; os outros e `make` sem alvo rodam sem pedir, qualquer que seja a receita, e o que era negado dentro de uma receita deixa de ser visto. Atenção ao atualizar: `uv tool install --force .` e `aifw claude enable`.
- Ajustes pequenos da auditoria (ADR-0095, PRAC-61; emenda o ADR-0074 e o ADR-0075): aprovam também "aprovo o plano" (ou "a mudança", "tudo"), "pode prosseguir", "pode continuar" e "sim 👍"; `validate --change` de L2 sem aprovação avisa sem bloquear; adoção aprovada continua `current` quando arquivos entram ou saem, e lista a diferença; `impasse attempt` e `revalidate` recusam evidência que não é arquivo do projeto, `runs show` de sessão inexistente falha e avaliações simultâneas não repetem o id. Atenção ao atualizar: `uv tool install --force .` e `aifw claude enable`.
- Proteções do hook (ADR-0093, PRAC-59; altera ADR-0037, ADR-0072, ADR-0084 e ADR-0090): o push é julgado pela pasta e pela branch em que vai rodar (`cd`, `git -C`, `checkout` e `switch` da linha; só uma corrente de `&&` no mesmo nível, com comandos que o hook entende, prova que a troca aconteceu, senão vale também o lugar de antes); uma barra invertida no fim de um comentário não junta a linha seguinte; a documentação diz que `externalServices.writes: denied` não alcança conectores MCP. Atenção ao atualizar: passam a pedir deploys e mudanças em produção com `wrangler`, `railway`, `supabase` remoto, `prisma migrate deploy`, `aws`, `az`, `heroku`, `eas`, `pulumi`, `cdk` e `serverless`, o push que cai na branch padrão pela troca na própria linha e o push sem destino quando o hook não resolve a pasta ou a branch; passam a ser negados `.netrc`, `_netrc`, `.pypirc`, `.git-credentials`, `.aws/credentials`, `.claude/.credentials.json`, `.docker/config.json`, o `.npmrc` fora do projeto e mostrar na tela uma variável com nome de segredo (o gate de segredos do `aifw validate` continua com a lista de antes). Deixam de pedir `wrangler deploy --dry-run` e, com a sessão na branch padrão, o push ligado por `&&` a uma troca para branch ou pasta de trabalho (em HEAD destacado, também o push para branch de trabalho depois de `switch` ou `cd` na linha, ou com `git -C`). Rode `uv tool install --force .` e `aifw claude enable`.
- A atualização automática do PC também roda `aifw claude install`, que atualiza o comando global `/aifw` (PRAC-60). Num PC com a tarefa já instalada, a primeira atualização só traz o script novo (a tarefa roda uma cópia, renovada no fim da rodada); o `install` roda a partir da seguinte. Ao terminar uma atualização, uma notificação do Windows mostra "aifw atualizado" e o commit, também a partir da segunda atualização depois do merge.
- O hook pede só o que importa (ADR-0090, PRAC-51; altera ADR-0025, ADR-0034, ADR-0037, ADR-0049, ADR-0056, ADR-0072, ADR-0077, ADR-0078 e ADR-0081): não pedem mais instalar pacote, programa ou projeto e `git clone` (a chave `installs: ask` do `permissions.yaml` restaura o pedido), excluir arquivo do AIFW (só a pasta raiz do projeto, uma que a contenha ou as pastas `.aifw` e `.claude` inteiras, do projeto ou da home), escrita HTTP em localhost, nome de rede em código Python ou JavaScript (com `opaqueCode: allow`), `git push --force-with-lease` em branch de trabalho e commit na mesma linha de outros comandos (com `commits: allow`, que também deixa de negar). Atenção ao atualizar: `uv tool install --force .` e `aifw claude enable`. O que `npx`, `uvx`, `npm exec`, `pnpm dlx` e afins rodam é julgado como o comando direto, e `wrangler deploy` passa a pedir. `--force-with-lease` com destino que o hook não resolve (variável, `$(...)`) pede; `>> /dev/null` e `&> /dev/null` deixam de contar como escrita; `dart`/`flutter pub ... publish` com opções no meio passam a pedir, `npm x` conta como instalação e localhost com proxy no comando pede.
- Só teste que terminou bem conta como verificação (ADR-0089, PRAC-55; emenda o ADR-0074): teste em segundo plano não conta, e `aifw validate` terminado sem bloqueio grava a própria verificação no log da sessão; ajuda, versão, listagem de testes, execução simulada e `aifw validate` no nível L0 não contam; passam a contar `unittest`, `vitest`, `jest`, `mocha`, `playwright test`, `tox`, `nox`, `bun test`, `deno test`, `make test` e scripts `test:*`, também por `npx`; o Stop não cobra o código que veio da branch padrão remota sem commit próprio que o toque; a leitura do log espera a trava de outro processo. Nenhuma decisão de permissão muda. Atenção ao atualizar: `uv tool install --force .` e `aifw claude enable`.
- A conversa avisa o merge sem depender do Auto-fix (PRAC-57; revê em parte o ADR-0071): o Auto-fix do app não acorda a sessão com o merge nem com o review do Merger, então os PRs 59, 61 e 72 foram mergeados sem aviso. Agora toda sessão que abre um PR deixa uma espera com `gh pr view` em segundo plano (comando em `references/multica.md`), religada se acabar ou se o PR ficar com o usuário (PRAC-58), e confere o PR ao acordar. Só instruções, sem código. Limite: com o app fechado, o aviso sai quando a conversa voltar. Atenção ao atualizar: rode `aifw claude enable`, cole de novo a saída de `aifw claude projects` e regrave na Multica o passo 8 das instruções do Merger.
- Cortes e fechamento de mudança (ADR-0088, PRAC-53): saem `aifw assess report`, `aifw assess verdict` e os modelos `spec.md`, `technical-plan.md`, `constitution.md`, `capability-spec.yaml`, `project-charter.yaml`, `impasse.yaml` e `policy-set.yaml`; `spec status --set ready` e `spec archive` bloqueados mostram código, mensagem e ids de cada achado, e a skill deixa de pedir `spec validate`, `spec analyze` e `spec sync` no fechamento (os comandos ficam). Atenção ao atualizar: script que usa `assess report|verdict` passa a falhar com erro de uso; rode `aifw claude install` e `aifw claude enable`.
- A conversa do PR resolve o conflito (ADR-0087, PRAC-52; revê em parte os ADR-0069, ADR-0071 e ADR-0085): com ou sem `spec.multica`, ela faz `git merge` da branch padrão, testa e faz push; com `spec.multica`, comenta no PR o resumo por arquivo e devolve a issue ao Merger só se ela estiver com ele. O agente de conflitos vira reserva: ao acordar, agenda uma rechecagem em 30 minutos e só resolve se o PR seguir em conflito. Só instruções, sem código. Atenção ao atualizar: rode `aifw claude enable`, cole de novo a saída de `aifw claude projects` e regrave na Multica as instruções do Merger (passos 4 e 6) e do agente de conflitos (rechecagem em `docs/merger.md`).
- Suíte menor e mais rápida (PRAC-46): saem 208 casos redundantes (2.288 para 2.081, com um teste novo da importância) e `tests_python/fixtures/commands.json`; a fixture `repo` monta o repositório git uma vez por processo e o copia para cada teste. Só testes: nada a atualizar.
- O Merger volta sozinho ao PR (ADR-0085, PRAC-41; acrescenta aos ADR-0069 e ADR-0071): depois de um conflito resolvido, quem resolveu (a conversa do PR ou o agente de conflitos, ADR-0087) devolve a issue tirando e pondo a atribuição, o que inicia nova execução do Merger (atribuir a quem já é o responsável não fazia nada); depois de uma recusa corrigida, a sessão atribui a issue de novo ao Merger, sem `rerun-task`, e na terceira recusa do mesmo PR pergunta à pessoa; L3 CRITICAL e dúvida de nível continuam com o usuário. Os reviews do Merger começam com um prefixo fixo, pelo qual a sessão conta as recusas (a mesma conta do GitHub impede contar pelo autor). Só instruções, sem código: `SKILL.md`, `references/multica.md` e `docs/merger.md` (nova seção com o passo 8 do Craude). Atenção ao atualizar: rode `aifw claude enable`, regrave o passo 8 nas instruções do Craude e as instruções do Merger (passos 2, 3, 4 e 8, com o prefixo `Merger: recusado|aprovado|fica com o usuário` nos reviews) na Multica, e cole de novo a saída de `aifw claude projects`.
- Fluxo mais leve (ADR-0083, PRAC-35): `aifw-executor` e `aifw-quick` declaram `tools` (Read, Edit, Write, Grep, Glob, Bash, PowerShell, Skill, Monitor, TaskStop), sem `Agent` nem conectores MCP; o gate `tests` e a CI rodam `pytest -q -n auto` com `pytest-xdist` no extra `dev`; a CI roda em `push` só na `main`, e o PR gera uma execução. Atenção ao atualizar: rode `aifw claude enable` e `uv tool install --force .`; quem clona roda `uv sync --extra dev` antes do gate; uma branch sem PR fica sem CI até o PR abrir; o executor não usa mais MCP.
- Revisores gravam o `independent-review.md` só com a ferramenta Write (PRAC-43): `aifw-qa`, `aifw-adversary`, `aifw-security` e `aifw-tester` passam a ter a instrução na seção `## Saída`, já na primeira tentativa, em vez de tentar o Bash (que o hook nega) e depois o Write. O hook não mudou. Atenção ao atualizar: rode `aifw claude enable` (os templates são copiados por ele).
- `aifw-qa` busca fora do diff (PRAC-38): em vez de só conferir a documentação do diff, lista o que a mudança alterou, procura no projeto todo o termo antigo (docs, README, specs em vigor, templates, mensagens, comentários, CHANGELOG, todo ADR aceito, também o que a mudança contradiz sem rever; só o ADR substituído ou emendado no ponto, os lançados e `changes/archive/` são histórico) e reprova com um texto em vigor que a mudança tornou falso, registrando na seção `## QA` os termos e o que achou; quando ele reprova, a correção volta só a ele (`revisao.md`). Corrige também as ressalvas do PR 63: a forma sem trava do `$EMPTY -h` e as nuances da resposta de aprovação no `SKILL.md`. Atenção ao atualizar: rode `aifw claude enable`.
- O `#` no meio da palavra não esconde mais comando do hook (ADR-0084, PRAC-39; revê a ajuda do ADR-0082): `echo a#b && gh pr merge 1` é lido inteiro (o hook lê o `#` do bash e o antigo, e vale o mais severo). O `hosts.yml` do `gh` é negado como segredo, também o de um projeto em `gh/`; `gh api graphql` só é leitura com a consulta inteira escrita no comando, e pede a consulta que vem inteira ou em parte de fora das chaves (arquivo, `--input`, `$(...)`, variável no lugar da consulta) ou a chamada sem consulta; `$VAR` dentro de `{}` ou `()` e um campo extra em variável (`-F "$Q"`) ao lado de uma consulta escrita seguem como leitura; `gh <alias> -h` e `gh <extensão> --help` pedem. Durante um impasse, comando que junta exclusão e código que o hook não lê (`eval "$X"; rm -rf build`) passa a contar como destrutivo. Atenção ao atualizar: `uv tool install --force .`.
- Escritas do `gh` deixam de passar como leitura (ADR-0082, PRAC-34; revê a parte do `gh` do ADR-0037): só roda como leitura o que o hook conhece (`list`, `view`, `watch`, `get`, `search`, `status`, `--help` e afins); `gh secret set`, `ssh-key add`, `gist create`, `extension install` e qualquer comando ou alias desconhecido passam a pedir confirmação. `gh gist create|new|edit` contam como publicação, `gh gist clone`, `extension install|upgrade` e `skill install|update` como instalação, e `gh run rerun|cancel`, `label create|edit` e `discussion create|comment|edit` seguem `externalServices.writes`. `-R`/`--repo` em qualquer posição não muda a decisão, `gh auth status -t` e `--show-token` e `gh config get oauth_token` são negados como `gh auth token`, `gh discussion comment --delete` pede, e as opções coladas ou agrupadas (`curl -dx`, `curl -sXPOST`, `gh api -fk=v`, `wget --method=POST`, `Invoke-RestMethod -Method:Post`) valem como a forma separada. Os textos de confirmação de push protegido e de publicação citam conta e configurações do GitHub e gist. Atenção ao atualizar: `uv tool install --force .`; uma leitura do `gh` fora da lista passa a pedir até entrar nela.
- Escrita externa proibida vale para PR e comentário (ADR-0080, PRAC-33; revê ADR-0077): com `externalServices.writes: denied`, abrir ou comentar PR e issue no GitHub (`gh`, `gh api`, `curl`) passa a ser negado com `policy-denies-external-write`, mesmo com `remoteMutation: branches`; a leitura segue livre. Atenção ao atualizar: um projeto com `denied` e `branches` deixa de abrir PR pelo agente (a saída é `human-approval` ou `allowlist`), e o hook novo só vale depois de `uv tool install --force .`.
- Skill `aifw-workflow` curta, com arquivos de apoio de leitura obrigatória (ADR-0079, PRAC-30): o Claude Code devolve só os primeiros 5.000 tokens de cada skill depois de compactar, e o `SKILL.md` tinha 27,5 mil caracteres. Agora tem no máximo 12.000 (teste, na cópia instalada) e manda ler `references/revisao.md`, `mudancas.md`, `multica.md` e `intake-impasse.md` antes do passo de cada um; o texto da skill não mudou de regra, e o hook ganhou a trava. O hook nega, por agente, chamar um revisor, `aifw spec new|request-approval|archive`, `gh pr create` (só com `spec.multica`) e `aifw impasse open` enquanto o arquivo do passo não foi lido inteiro com a ferramenta Read, e volta a exigir depois de compactar ou limpar a conversa (`resume` não); arquivo ausente nega com o comando de correção. O hook prova a abertura do arquivo, não a obediência; intake, adoção e PR aberto por outra via não têm trava. `aifw claude enable`, `check` e `disable` tratam os cinco arquivos como o `SKILL.md`, e o `enable` devolve também `referenceBackups`. Atenção ao atualizar: rode `aifw claude enable` em cada projeto, senão o hook nega esses passos. `-h`/`--help` logo depois de outra opção (`gh pr create --title -h`) é valor dela e não libera o passo; o `SKILL.md` traz também os códigos de saída do `aifw` e a regra da resposta de aprovação, que não sobrevivem sem ele depois de compactar.
- Atrasos da revisão (ADR-0078, PRAC-29; revê ADR-0072 e ADR-0073): o pacote do `aifw-security` e do `aifw-adversary` lista cada arquivo com caminho absoluto exato e proíbe comando, subagente e web; o `agy` roda com `timeout 600`, esperado em laços de até 165 s, e só a resposta vazia ganha nova tentativa; o `aifw-qa` espera o `validate` sem `sleep` fixo e não roda a suíte avulsa; com `commits: allow`, o commit na mesma linha de escrita local ou de código que o hook não lê (script, `eval`, programa desconhecido) passa de confirmação para negação, com a orientação de rodar o commit em chamada própria; ao lado de leitura ou escrita externa não liberada ou de segredo, e com `commits: ask`, continua pedindo. Atenção ao atualizar: o texto dos subagentes e da skill mudou, rode `aifw claude enable` depois de atualizar.
- Auto-fix em todo PR: a skill `aifw-workflow` e as instruções do Claude Projects mandam a sessão ligar o monitor de PR ao abrir um PR (`set_monitor` com `auto_fix` no app desktop, `subscribe_pr_activity` na nuvem), corrigir CI falhando e comentários de revisão, e resolver o conflito com a branch padrão (ADR-0087). Vale com ou sem `spec.multica`. Atenção ao atualizar: rode `aifw claude enable` e cole de novo a saída de `aifw claude projects` nas instruções do projeto.
- Estrutura do hook e comandos novos (ADR-0077, PRAC-24):
  - `hooks.py` dividido em quatro módulos por trabalho: `hook_control`, `hook_roles`, `hook_session` e `hooks`, que continua a entrada (`aifw-hook`, `python -m aifw.hooks`). As funções mudaram de lugar com o corpo igual.
  - `aifw hook explain`: mostra a decisão do hook (`allow`, `ask`, `deny`), os motivos e o tipo de cada parte de uma chamada, por `--command`, `--file` ou `--input <payload>`, sem executar nem gravar no log. Não avalia as regras de sessão (orquestração, delegação, pedido pendente).
  - `aifw claude disable`: tira os hooks do AIFW de todos os eventos (os da pessoa ficam), apaga a skill e os subagentes intactos, lista as cópias editadas sem apagar e desliga o headroom. Não mexe em `aifw.yaml`, `.aifw/`, `.gitignore`, cópias `.bak` nem nos hooks do graphify (mostra `graphify hook uninstall`). Comando da pessoa: só no terminal dela, negado no shell do agente.
  - `aifw impasse decide --reject` grava a rejeição e devolve o caso a `OPEN`, congelado; `aifw impasse close --id --reason --by` encerra um caso não resolvido sem revalidação, grava `closure` e descongela (comando da pessoa, como o `claude disable`). `impasse open` com id repetido dá erro do AIFW, sem traceback.
  - Hook: num worktree, o arquivo `.git` e a pasta `.git` do checkout principal são núcleo fixo; no Windows, `/c/...` e `/tmp/...` são lidos como `C:/...` e o diretório temporário do sistema nas checagens de arquivo; `tasks.yaml` ilegível numa mudança aprovada mantém a orquestração e o escopo, com plano vazio; o início de sessão apaga também `runs/verdicts/*.json` com mais de 30 dias.
  - A versão fica só em `pyproject.toml` e `python/aifw/__init__.py`, amarrados por teste.
  - Atenção ao atualizar:
    - `externalServices.writes: denied` passa a negar também a escrita em serviço fora da allowlist, que antes pedia confirmação.
    - `dataClassification` com valor fora da lista (`confidencial`, por exemplo) passa a valer `restricted`: o avaliador não envia o pedido e escritas externas são negadas; o motivo cita o valor.
    - Nomes internos saíram de `aifw.hooks` para os módulos novos (`summarize_runs` está em `aifw.hook_session`); o pacote não promete API de módulo.
    - O texto do `aifw-security` mudou: rode `aifw claude enable` depois de atualizar.
- Cortes e decisões (ADR-0076, PRAC-23):
  - Saiu a prova por commit assinado (`signing.py`): Charter, adoção e decisão de impasse valem sem assinatura, e `git commit -S` é um commit comum para o hook.
  - Saiu o resolvedor de autoridade: `policy.py`, `aifw resolve build`, `aifw resolve check`, `.aifw/effective-policy.json`, `.aifw/framework.lock.yaml` e os dois schemas. `policies/core.yaml` e a Constituição ficam.
  - Avaliador só com o recurso `tasks`: saíram `impasse`, `intake` e `traceability`, os avisos `weakAnswers` (`intake status`) e `weakTraces` (`spec analyze`), `criteria` e `criteriaMet` do relatório e o aviso de relatório pronto no início de sessão. `spec.assessment.mode` aceita `"on"`; `shadow` continua valendo.
  - Contexto sem snapshot: saíram `context index --write`, a comparação com `.aifw/context-index.json`, o achado `DOCUMENT_CHANGED`, o schema do índice e a validação de `scope`, `intents` e `required`. `context index` e `context check` devolvem o mesmo inventário.
  - Saíram a pasta `evals/`, o schema e o template `change-case` e a sondagem de WSL do `aifw doctor`.
  - Projeto novo (`init`, com ou sem `--python`) nasce com o gate `independent-review` `hard`.
  - O piso de risco do diff no hook de pedidos soma o diff contra o merge-base do branch padrão (`origin/HEAD`, `main`, `master`) ao diff contra `HEAD`; sem ele, só `HEAD`. `change assess --diff` não muda.
  - Toda tentativa sem sucesso (`failure` ou `inconclusive`) conta no limite do impasse.
  - Atenção ao atualizar:
    - `aifw resolve build/check` e `aifw context index --write` deixam de existir.
    - O JSON do `aifw doctor` não tem mais as chaves `wsl` e `guidance`.
    - Projeto novo nasce com `independent-review` `hard`: `Resultado: reprovado`, ou a falta da linha, bloqueia o `validate --change` e o `spec archive`; `aifw validate --level L2` sem `--change` também bloqueia enquanto houver mudança L2 ou L3 ativa, aprovada ou não, e aponta o `--change` de cada uma. Projetos existentes mantêm o que têm no `.aifw/gates.yaml`.
    - Tentativa inconclusiva conta no limite do impasse: um caso pode abrir antes.
    - No hook, o piso sai do que a branch mudou em relação ao branch padrão somado ao que a árvore mudou em relação ao último commit; um commit que desfaz outro tira o arquivo da conta.
    - `approvals.requireSignedCommit` é ignorada; os nomes `impasse`, `intake` e `traceability` em `spec.assessment.features` também.
    - Os avisos `weakAnswers` e `weakTraces` saíram.
    - `.aifw/effective-policy.json`, `.aifw/framework.lock.yaml` e `.aifw/context-index.json` antigos ficam sem leitor e podem ser apagados pelo dono do projeto.
- CLI, specs, adoção e contexto (ADR-0075, PRAC-22):
  - Saída 2 em bloqueio (antes 1): `BLOCKED` (novo código: `spec status ready` e `spec archive` com bloqueios, validação ausente ou defasada), `APPROVAL_REQUIRED` e `IMPASSE_OPEN`; os outros erros saem com 1. Scripts que conferiam 1 precisam aceitar 2.
  - A CLI procura o `aifw.yaml` subindo pastas: um comando rodado numa subpasta age na raiz. Arquivos gravados antes em `subpasta/.aifw/` ficam órfãos e podem ser apagados. Sem projeto, só rodam `init`, `doctor`, `template list`, `claude install`, `claude projects`, `secrets scan` e `change classify` sem `--diff`. `init` dentro de um projeto é recusado. No Windows, a recusa de aprovação diz para usar o PowerShell ou o Windows Terminal, não a janela do Git Bash.
  - `adopt status` mostra `stale` (com `added` e `removed`), antes da aprovação, quando o repositório mudou depois da descoberta salva; a data de verificação não entra mais no digest.
  - `adopt apply` só acrescenta: entidade já no catálogo não é reescrita; candidato com id de entidade `manual` sai em `skipped`; descoberta com fonte ausente sai em `missingSources`; `appliedEntityIds` (`entities` na CLI) traz só o que entrou; a aprovação só cai quando entra algo novo.
  - Descoberta e índice de contexto seguem o git (`git ls-files`); um Component por pasta; ids repetidos param a análise com os caminhos; manifest ilegível vai para `unknowns`.
  - `intake set` grava o texto cru nos campos de texto (`--value 123` fica `"123"`); um texto solto num campo de lista vira lista de um item.
  - `init` não cria os READMEs de `contracts/`, `docs/adr/` e `docs/runbooks/` que já existem, e falha antes de gravar quando o `.gitignore` não é UTF-8.
  - Specs: delta sem operação (`EMPTY_CAPABILITY_DELTA`) e id de requisito ou cenário já usado nas specs aceitas bloqueiam a validação; a seção de um artefato é procurada só em títulos `##` ou mais fundos e vai até o próximo título de nível igual ou menor.
  - Gates: o timeout mata a árvore de processos do comando; um só resultado `human-approval`; `independent-review.md` ausente vira `not-run`; o resumo do `context-integrity` traz os códigos e os primeiros caminhos.
  - Impasse: `success` resolve o caso mesmo repetindo a estratégia; caso `RESOLVED` recusa tentativa nova.
  - `secrets scan` lê também `.aifw/changes/` (a linha aceita `aifw:allow-secret`) e arquivos de qualquer tamanho; `--history` sem git é erro.
  - Contexto: link só precisa existir dentro da raiz (aceita `/docs/x.md`); link entre crases não conta; front matter sem fechamento vira corpo; o hash ignora o fim de linha, então documento em CRLF mostra `DOCUMENT_CHANGED` uma vez, até o próximo `aifw context index --write`.
  - `claude check` acusa skill ou subagente diferente do template atual; `claude enable` tira só os comandos do AIFW de uma entrada de hook e mantém os da pessoa; os dois recusam `hooks` com forma inesperada, e o `doctor` mostra esse erro sem cair.
  - Avaliador: arquivo de documentação não levanta `touchesAuth` nem `production`; `author` não conta como auth; a lista de revisores segue a cascata da classe mais os gatilhos.
  - YAML gravado com aspas em textos que o leitor tomaria por número (`1e5`, `08`); o build apaga `build/lib/aifw` antes de copiar; a referência da CLI é gerada com 80 colunas e sem cor.
- Confiabilidade do hook e da aprovação (ADR-0074, PRAC-21):
  - Saída do hook em UTF-8. Um erro dentro do hook vira pedido de confirmação no PreToolUse e entrada `HookError` no log nos outros eventos. Logs JSONL com trava de arquivo; a leitura pula linha ruim. Toda chamada do git em UTF-8, com listas por NUL; a aprovação grava `human:<nome>` com hífen no lugar do espaço.
  - Stop: conta código commitado depois da verificação; compactação e retomada não regravam o estado inicial; funciona em projeto numa subpasta do repositório; não cobra testes enquanto o plano espera a resposta.
  - Aprovação pelo chat: só a resposta feita inteira de aprovação aprova; "?" nunca aprova; o rótulo "Sim, aprovar ..." do card aprova, salvo quando o resto segura algo ("sim, aprovar, mas espera"). "Aprovo, só adiciona mais uma coisa" e "Aprovado, não esqueça de rodar os testes" deixam de aprovar. `request-approval` aceita o id entre aspas; aprovar no terminal apaga o pedido e destrava a sessão.
  - Gate `independent-review`: conta toda linha `Resultado:` fora de bloco de código e de citação; qualquer `reprovado` reprova; a aprovação precisa terminar a linha.
  - Avaliador: o veredito só sobe dentro da sessão (revê o item 2 da ADR-0053); `aifw change assess` substitui sempre; a resposta que aprova um plano não é avaliada; erro 4xx (menos 429) não é repetido, no máximo 2 tentativas de 4 s; um `redact` só, com todos os padrões de segredo.
  - Menos falsos bloqueios: núcleo fixo casado pelo caminho inteiro, com `change.yaml` e `approval.md` contando só sob `.aifw/changes/` (no shell, o nome com uma pasta fora de `.aifw` antes dele, como um `approval.md` numa pasta de documentação, não conta; o nome sem pasta, como em `find -name change.yaml`, continua contando); `command -v`, `uv tool list` e `git check-ignore` passam; comando de aprovação só é negado como argumento do `aifw` e sem `--help`. `Monitor` segue as regras de shell e entra no matcher do PreToolUse: rode `aifw claude enable` de novo (`aifw claude check` acusa). `fable` fica acima de `opus`, modelo desconhecido conta como topo e os textos dizem "agente principal".
- Revisão mais rápida (PRAC-20): `aifw-security` e `aifw-adversary` rodam em paralelo na rodada 1 (devolvem a seção na resposta e a sessão a grava no `independent-review.md`); o `agy` vai em segundo plano com `timeout 300`; o `aifw-qa` roda `validate` e a suíte uma vez cada (reaproveita `evidence/tests.txt`); o adversário reproduz só o cenário do achado; a sessão acompanha o PR entregue ao Merger e avisa o veredito, que o Merger publica como review do PR (`docs/merger.md`).
- Menos pedidos de permissão do hook (ADR-0072): commit na mesma linha de `git push`, `gh pr create/view` ou `ruff check` sem `--fix` (e `ruff format --check/--diff`) deixa de ser "misto"; `ssh`, `scp`, `sftp` e `rsync` para host listado em `spec.externalAllowlist` (`linucao` neste repo) viram escrita nesse serviço; a negação de shell que escreve a um revisor orienta a usar a ferramenta Write fora do projeto, e a skill `aifw-workflow` manda commitar em chamada própria.

- `aifw claude enable` liga o headroom por padrão (ADR-0070): sem a opção vale `--headroom on`, com as mesmas salvaguardas; `--headroom off` continua desligando, mas não fica guardado.

- Novos papéis da cascata (ADR-0069): `aifw-security` (novo, revisão de segurança do código, back e front) e `aifw-adversary` viram invólucros em Sonnet que chamam o Gemini 4 Neon pelo Antigravity CLI (`agy --mode plan`), com o id em `spec.review.externalModel` do `aifw.yaml` e reserva no Claude Opus quando o Neon está indisponível; `aifw-tester` (novo) faz QA visual com prints em `evidence/screens/`. O avaliador pede o security no nível CRITICAL ou com diff sensível e o tester com UI no diff; o hook os trata como revisores e classifica `agy -p --mode plan` como leitura. `docs/merger.md` traz as instruções do agente Merger da Multica, que mergeia por squash exceto L3 CRITICAL, revisa a resolução de conflitos (com o PR em conflito o Merger comenta e aguarda; a conversa do PR, ou o Craude na reserva, resolve e devolve a issue, ADR-0087) e usa as skills `code-review`, `differential-review` e `sharp-edges`, e a skill manda atribuir a issue a ele depois do PR.
- Os testes desligam `commit.gpgsign` e `tag.gpgsign` (`tests_python/conftest.py`), para a frase-secreta do GPG global não ser pedida a cada commit em repositório temporário.
- `aifw spec archive` grava no arquivo só o `change.yaml` da mudança; as changes já arquivadas foram podadas para o `change.yaml` (~34 mil linhas a menos); o contexto completo fica no git (ADR-0067).
- O modelo padrão do avaliador (`aifw change assess`) passa de `perplexity/pplx-decider-v1.2` para `perplexity/pplx-decider-v1.3:free`, gratuito e mais rápido, com o mesmo contrato (ADR-0068). `spec.assessment.model` continua permitindo fixar outro.
- O hook deixa de negar `claude -p --chrome` (delegar tarefas de navegador), salvo com flags que reusam a sessão ou desligam a governança (`-c`, `--resume`, `--session-id`, `--bare`, `--settings`, `--permission-mode` etc.); `claude -p` sem `--chrome` segue negado (ADR-0063).

### Removido

- Integração com o headroom (ADR-0086, PRAC-45; substitui ADR-0066 e ADR-0070): saem a opção `aifw claude enable --headroom`, a gravação e a remoção das chaves pelo `enable` e pelo `disable` e o aviso do `aifw claude check`. O app do Claude ignora as chaves e o proxy não recebeu nenhuma chamada do Claude em `/v1/messages`. Se restarem `ANTHROPIC_BASE_URL=http://127.0.0.1:8787` e `ENABLE_TOOL_SEARCH=true` no `env` de `.claude/settings.local.json`, apague as duas à mão. Atenção ao atualizar: rode `aifw claude install` (o comando global `/aifw` mudou); `--headroom` passa a falhar como opção desconhecida.
- `aifw context select` e o recurso `context` do avaliador em modo sombra (ADR-0065): `select_context`, `review_context` e as entradas `context` de relatório e vereditos saem; `context index`, `context check` e o gate `context-integrity` ficam. `context` em `spec.assessment.features` é ignorado e `assess --feature context` é recusado.
- Workflow `.github/workflows/resolve-conflicts.yml` e a capability `github-claude-action` (ADR-0064; substitui o ADR-0059): a resolução de conflitos passou para um agente externo. O secret `ANTHROPIC_API_KEY` e o app do Claude no GitHub deixam de ser usados e podem ser revogados.
- Perfis `flutter-mobile` e `web-ts` e flags `--flutter` e `--web` do `aifw init` (ADR-0060; substitui o ADR-0004 e emenda o ADR-0006): só `--python` permanece; `spec.profiles` com um perfil inexistente falha em `resolve` com erro claro, antes de gravar a política.
- `aifw assess eval`, `assessment_eval.py` e `evals/assessment/` (ADR-0057). O relatório e os vereditos do avaliador ficam.
- `aifw audit` (ADR-0058): `aifw map check` e `aifw adopt analyze --json` entregam o mesmo, e nenhum hook, skill, template ou CI o chamava. A nota de migração em `docs/migrations.md` indica os substitutos.
- `aifw instructions build/check`, o gate embutido `instructions-integrity`, o módulo `instructions.py`, o template de instruções do projeto, o requisito `REQ-CONTEXT-INSTRUCTIONS`, a entidade `component:agent-instructions` do catálogo e o parágrafo da skill (ADR-0058): nenhum projeto usava. Um `.aifw/gates.yaml` com `instructions-integrity` deve remover o gate; os blocos `<!-- aifw:instructions -->` já gerados viram texto comum e podem ser apagados à mão. `doctor`, `validate` e `claude projects` ficam.
- Remoção dos catálogos de decisão e de princípios (ADR-0061; substitui ADR-0005, ADR-0007 e ADR-0029 e altera ADR-0013):
  - CLI: `aifw decision list`, `aifw decision recommend`, `aifw decision approve` e `aifw principle list`, sem substituto; o argparse recusa o comando. Uma decisão nova vira uma ADR.
  - Módulo `catalogs.py`, pastas `decision-catalogs/` e `principle-catalogs/`, schemas `decision-catalog`, `principle-catalog`, `decision-record` e `decision-case`, `docs/decision-catalogs.md` e `docs/engineering-principles.md`.
  - Avaliação `decisions` do modo sombra: a chave `decisions` em `spec.assessment.features` é ignorada e pode ser removida.
  - `.aifw/decisions/` e `.aifw/decision-cases/` não são apagados, e o hook continua protegendo os registros já aprovados.
  - A skill `aifw-workflow` e o `aifw-qa` deixam de citar os catálogos; o eixo Standards usa os padrões documentados do repositório e a lista de smells da skill `code-review`.

### Alterado

- CI: a matriz de testes roda só Python 3.11 (Windows e Ubuntu), de 4 para 2 jobs; a conferência da referência da CLI segue em Python 3.14, isolada, no job Ubuntu (PRA-13).
- Saem os comandos de roteamento FAST/WORK/BRAIN (ADR-0062; mesmo critério do ADR-0047): `aifw route explain|status|eval`, `OPERATIONS`, a tabela `.aifw/routing.yaml` (e a entrada do scaffold), `schemas/routing.schema.json`, `evals/routing/` e `docs/runbooks/routing-regression.md`; de `routing.py` saem `ALIASES`, `route_task`, `load_routing`, `routing_state` e `evaluate_routing_cases`. Ficam `classify_change` (com `suggestedRoute`), `derive_signals`, `changed_files` e `change classify --complexity`. O hook deixa de proteger `.aifw/routing.yaml`; nos projetos adotados o arquivo fica inerte e pode ser apagado (nota em `docs/migrations.md`). A regra `routing.eval-before-automation` vira `delegation.capability-ceiling` (só o teto de capacidade dos agentes delegados). `docs/routing.md` perde as seções FAST/WORK/BRAIN e Ativação; a skill `aifw-workflow` não cita mais `route explain`.
- Hook pede confirmação só para excluir arquivos do AIFW, instalar e ações remotas irreversíveis (ADR-0056; altera ADR-0037, ADR-0039 e ADR-0054): arquivos de controle, edição fora dos `paths` do plano (`changeScope` passa a `allow` por padrão), commit com controle alterado e leitura externa fora da allowlist deixam de pedir; o núcleo fixo (`.git/`, `.husky/`, `change.yaml`, `approval.md`, `.aifw/runs/`, `.aifw/impasses/`, `.claude/settings*`, `evidence/validation.json`) é negado sem perguntar; a exclusão (`rm`, `Remove-Item`, `git rm`, `find -delete`, recursiva ou não) só pede quando atinge `aifw.yaml`, `.aifw/`, a skill e os subagentes do AIFW ou uma pasta que os contenha (excluir `.claude/settings*` é negado, por ser núcleo fixo); `Select-Object`, `Select-String`, `Format-*`, `Out-String`, `Measure-Object`, `Sort-Object`, `Where-Object`, `Write-Output`, `Write-Host`, `ConvertTo/From-Json` e literais de string são leitura no PowerShell; com o plano esperando o "sim", `mcp__hearthbot__*`, `AskUserQuestion` e `mcp__claude-code-remote__send_message` passam.
- Cascata rebalanceada em L1 SAFE, L2 FAST e L2 SAFE (ADR-0055): L1 SAFE passa ao `aifw-quick` (Haiku); L2 FAST e L2 SAFE perdem o planejamento do Opus e vão ao `aifw-executor`, que faz a tarefa inteira; L2 FAST fica só com testes e gates e L2 SAFE com o `aifw-qa`. `plan_rule`, `execute_rule`, `review_rule` e `required_rank` (piso da delegação) seguem a tabela; skill, subagentes e documentação atualizados.
- Hook sem falsos positivos de arquivo de controle (ADR-0054): o hook procura o nome de um arquivo de controle só nos trechos de shell que escrevem, sem o corpo dos heredocs, sem as leituras (numa leitura com redirecionamento, como `git diff -- aifw.yaml > x.diff`, só o destino conta; o pipeline inteiro conta quando um trecho que escreve recebe a entrada do pipe, não sendo o primeiro, salvo `tee`, `Out-File`, `Set-Content`, `Add-Content` e `Tee-Object` com caminho explícito) e sem `git add`, `commit`, `push` e `fetch`; uma escrita real (`sed -i`, redirecionamento, `rm`, `cp`, `mv`, `git checkout`) continua pedindo. Os arquivos de controle nos `paths` de uma mudança aprovada não pedem mais, nem o commit com eles alterados, exceto o núcleo fixo (`.git/`, `.husky/`, `change.yaml`, `approval.md`, `.aifw/runs/`, `.aifw/impasses/`, `.claude/settings*`, `evidence/validation.json`) e a ampliação dos `paths` do `tasks.yaml` aprovado. Um script de heredoc num interpretador (`python - <<EOF`) deixa de ser lido para arquivos de controle, como `python arquivo.py`.
- Veredito do avaliador em toda tarefa e na delegação (ADR-0053): o hook `UserPromptSubmit` avalia a tarefa de um relay do coordenador ou de um wake mesmo sem pedido de aprovação pendente (mensagens citadas da pessoa e nota do coordenador, sem `<session-context>`) e grava o veredito da sessão, como também o de um `aifw change assess` da sessão principal; com `tasks` ligado, o PreToolUse nega a chamada `Agent` sem veredito ou abaixo da cascata (`aifw-quick` < `aifw-executor` < `model: opus`); um wake enviado antes do pedido de aprovação não aprova nem cancela.
- Revisão alinhada ao ADR-0048 (REQ-SUBAGENTS-REVIEW-FLOW): a skill `aifw-workflow`, o `aifw-qa`, `docs/routing.md` e o README deixam de dizer que toda L2/L3 tem duas etapas; só L2 CRITICAL, L3 SAFE e L3 CRITICAL têm adversário, e nos demais caminhos o `aifw-qa` é o revisor único e faz também o eixo Spec.
- `aifw claude projects` imprime o texto padrão para colar nas instruções de um Claude Project que usa o AIFW (coordenador só despacha threads; o "sim" vale na thread ou no chat principal, repassado como mensagem citada, e o toque num card não aprova (ADR-0051); merge é do usuário; depois do merge, lembrete de `git pull`, `uv tool install --force .` e `aifw claude enable`). Fonte: `templates/claude/projects-instructions.md`.
- Aprovação pelo relay do Remote Control (ADR-0051): o hook reconhece também o envelope `<project_claude_message>` e um `<relay from="coordinator">` solto, desde que o relay seja do coordenador; uma mensagem repassada que não seja "sim" deixa o pedido pendente em vez de cancelá-lo; sem a ferramenta de card, o pedido é feito no chat da thread.
- Limpeza de vocabulário defasado (ADR-0052): `docs/authority.md` não cita mais exceção temporária; a regra `routing.eval-before-automation` e `docs/migrations.md` citam `aifw route eval` em vez de conformance eval; as specs REQ-SUBAGENTS-REVIEW-FLOW, REQ-SUBAGENTS-REVIEW-PROFILE e REQ-ASSESSOR-SHADOW-METRICS ficam alinhadas ao ADR-0048 (perfil leve só em L3 SAFE; `criticalDemoted` pela complexidade L3).
- Limpeza de textos de recursos removidos (ADR-0050): a Constituição (§9 e §13), o princípio 6 do README e o Charter não citam mais break-glass, waiver nem exceção com expiração (ADR-0047); `aifw-planner`, `aifw-lead`, `aifw-worker` e `aifw-senior` deixam de ser descritos como parte da cascata nas specs de subagentes e do avaliador; os nomes só restam como negação ou como lista dos aposentados (ADR-0048).
- Classificação por complexidade e nível, e orquestração com cinco papéis (ADR-0048; substitui parte do ADR-0042):
  - O caminho do avaliador passa a ser a complexidade (L1, L2, L3) e o nível (FAST, SAFE, CRITICAL, do risco: baixo, médio, alto ou crítico), por exemplo `L2-SAFE`. Trivial e simples viram L1.
  - O agente principal (Opus) planeja só em L2 e L3 e nunca implementa. L1 delega direto. `aifw-quick` (Haiku) executa o nível FAST de L1 e L2; `aifw-executor` (Sonnet) executa o resto, em L3 CRITICAL chamado com `model: opus`.
  - `aifw-qa` revisa todo L2 e L3; `aifw-adversary` roda antes dele em L2 CRITICAL, L3 SAFE e L3 CRITICAL; L3 FAST usa só o QA. L1 só tem testes e gates.
  - Removidos `aifw-planner`, `aifw-lead`, `aifw-worker` e `aifw-senior` (templates, `.claude/agents`, skill, docs, `AGENTS` e testes). `aifw claude enable` apaga as cópias instaladas (uma editada vira `.bak`) e `aifw claude check` avisa se restar alguma. O aviso de `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` saiu, porque não há mais subagente que lance outro.
  - O perfil de revisão (ADR-0046) vale só em L3 SAFE, a única combinação com adversário e nível abaixo de CRITICAL.
  - `evals/assessment/tasks-cases.yaml` usa os novos caminhos. `criticalDemoted` e `pathBelowExpected` agora medem a complexidade L3 rebaixada.
- A aprovação do plano também vale quando a pessoa responde por uma thread do Claude Projects ou pelo Remote Control (ADR-0048):
  - O hook `UserPromptSubmit` extrai a mensagem de um `<wake>` com `from="human" trust="principal"` e as mensagens `<cited author="user">` de um relay do coordenador enviadas depois do pedido de aprovação. Mensagens de outros agentes e o texto do coordenador continuam sem aprovar.
  - O avaliador de tarefas também lê o pedido que chega por esse envelope.
- Em uma thread do Claude Projects, toda aprovação do AIFW sobe primeiro como card de decisão do projeto (ADR-0049):
  - A skill `aifw-workflow` e o hook `UserPromptSubmit` passam a exigir o card para o plano e para cada confirmação; o toque no card (`Chose "<opção>" on the decision card asking ...`) é lido como a resposta da pessoa, pelo rótulo da opção.

## 0.5.0 — 2026-11-29

O agente passa a trabalhar por subagentes de papel, com a mudança aprovada no chat e o caminho escolhido pelo avaliador de tarefas (ADR-0023 a ADR-0047). Quebra compatibilidade: saem `aifw waiver`, `aifw break-glass`, `aifw eval`, `aifw gates check`, `aifw route activate`, `aifw assess activate` e `aifw assess judge`; veja a migração em [docs/migrations.md](docs/migrations.md).

### Alterado

- Realocação e tolerância da configuração (ADR-0047):
  - `evaluate_routing_cases` saiu de `conformance.py` e foi para `routing.py`; `route eval` segue inalterado.
  - A chave `breakGlass` do `permissions.yaml` é opcional e ignorada pelo schema.
- Perfil de revisão pela natureza da mudança (ADR-0046):
  - Em L2 e L3 de risco baixo ou médio, o agente principal declara no chat `Perfil de revisão: completo`, `interface` ou `texto` antes de delegar e segue sem perguntar. Em `interface` (só estilo, layout ou componente visual) e `texto` (só docs, mensagens e comentários) só o `aifw-qa` revisa; risco alto ou crítico e a dúvida ficam com os dois revisores.
  - O `aifw-qa` confere primeiro se o diff cabe no perfil e faz também o eixo Spec; se não couber, devolve sem `Resultado:` e o agente principal chama o `aifw-adversary`.
  - O aviso do avaliador cita a exceção em PLANNED e CRITICAL com risco baixo ou médio. Gate, hook e demais subagentes não mudaram; não há campo novo.
- Graphify por padrão no `aifw claude enable` (ADR-0045):
  - Com o `graphify` no PATH, o `enable` acrescenta `graphify-out/` ao `.gitignore` (salvo se a pasta já existir), roda `graphify update .` uma vez quando não há `graphify-out/graph.json` e roda `graphify hook install` se há `.git` e `core.hooksPath` não está definido.
  - Sem o `graphify` no PATH, o resultado ganha só a chave `graphify` com uma linha; um executável achado dentro do projeto não é executado.
  - Falha, tempo esgotado, erro de execução ou `.gitignore` não gravável viram uma linha com o comando a rodar à mão; nunca derrubam o `enable`.
  - `--no-graphify` pula tudo, só naquela execução.
  - `graphify claude install` não roda e `aifw claude check` não relata o graphify.
  - O hook não mudou.
  - `ignore_local_logs` aceita a lista de entradas, e o cabeçalho do `.gitignore` novo é `# AIFW local files (not versioned)`.
- Comando de barra não responde à aprovação (ADR-0044):
  - Com um pedido de aprovação pendente, um `/comando` não aprova nem cancela: o pedido e o congelamento continuam, e um "sim" seguinte ainda aprova. "/sim" não aprova; digite "sim".
  - Limpeza: removido `.aifw/legacy/` (TypeScript antigo; segue no histórico do git).
  - Testes: asserção do plano B em `test_planner_lead_and_skill_carry_the_fallback` e NotebookEdit testado só com `notebook_path`, ambos mais fortes.
  - `cli.py` usa `assessment.FEATURES`, sem mudar a CLI.
  - `docs/claude-code.md` registra o padrão 1 do limite de aninhamento nas versões 2.1.217 e 2.1.218.
  - Comentários `shortcut:` de `hooks.py` e `indirect.py` ganham gatilho de atualização.
- Métricas do avaliador e checagem de aninhamento (ADR-0043):
  - `criticalDemoted` e `pathBelowExpected` passam a ser descritos como caminho pela complexidade (rótulo "Caminho CRITICAL (complexidade alta) rebaixado"); as chaves JSON não foram renomeadas.
  - `aifw claude check` avisa quando `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH` é menor que 2 no ambiente ou nos settings do projeto e do usuário; só aviso.
  - `aifw-planner` e `aifw-lead` implementam a parte eles mesmos, uma tarefa por vez, se a ferramenta Agent faltar ou o lançamento falhar, e avisam no resumo (templates, skill `aifw-workflow` e `docs/claude-code.md`).
  - O critério "nenhum CRITICAL rebaixado" da ativação do avaliador passa a proteger contra complexidade subestimada; o risco segue pelo piso do diff e por `exactByStage.risk`.
- Orquestração em cascata pela complexidade (ADR-0042):
  - O caminho vem da complexidade (trivial L0 FAST, simples L1 WORK, moderada L2 PLANNED, alta L3 CRITICAL); a importância deixa de mudá-lo, e os nomes dos caminhos ficam.
  - L0: `aifw-quick` e L1: `aifw-executor` planejam e executam sozinhos; L2: `aifw-planner` planeja e distribui a `aifw-worker`; L3: o agente principal planeja e divide entre `aifw-lead`, que usam `aifw-worker`. Em L2 e L3 os dois revisores rodam depois.
  - Exceção de risco: risco alto ou crítico em L0 vai a um `aifw-executor` sozinho, e em L1 a um `aifw-senior` (Opus), seguidos dos dois revisores. A governança (plano aprovado no chat, spec, ADR e revisores) segue o risco.
  - O agente principal só orquestra, em todos os níveis. Novos subagentes: `aifw-planner`, `aifw-lead`, `aifw-worker` e `aifw-senior`.
  - Os níveis de impacto do resto do framework (`--level`, `change.yaml`) não foram renomeados; o avaliador e a skill mostram o risco por extenso (baixo, médio, alto, crítico).
  - Sem pasta de mudança (L2/L3 de risco baixo ou médio), os revisores não têm `independent-review.md`: devolvem a seção `## Adversário` / `## QA` e a linha `Resultado:` na resposta, e o agente principal relata à pessoa. A skill e a documentação deixam claro que "sem revisor" em L0 e L1 vale só para risco baixo ou médio.
- Backup só de cópia editada e status livre no plano aprovado (ADR-0041): a skill e os subagentes instalados trazem o sha256 do corpo, e o `aifw claude enable` só cria `.bak` quando a cópia foi editada ou não tem o hash. Editar o `tasks.yaml` aprovado sem mudar os `paths` de nenhuma tarefa (trocar `status` ou título, por exemplo) deixa de pedir confirmação; mudar os `paths`, acrescentar ou duplicar uma tarefa com paths, uma edição que o hook não aplica, um YAML ilegível ou com chave duplicada, e o shell continuam pedindo.
- Orquestração obrigatória em L2/L3 (ADR-0040): com uma mudança aprovada ativa, o hook nega à sessão principal editar arquivos do projeto e manda delegar ao `aifw-executor` (ou ao `aifw-quick` numa tarefa rápida). Subagentes, a pasta das mudanças ativas e os caminhos de `orchestration.sessionPaths` seguem livres; `orchestration.mode: off` desliga. O L3 passa a ser executado pelo `aifw-executor` com plano do Opus, e os caminhos PLANNED e CRITICAL do avaliador citam o `aifw-quick`.
- Edição restrita ao plano aprovado (ADR-0039): com uma mudança aprovada ativa, editar arquivo fora dos `paths` do `tasks.yaml` dela pede confirmação, e o `tasks.yaml` aprovado vira arquivo de controle. A pasta das mudanças ativas fica livre, e comandos de shell que escrevem não entram na regra. `changeScope: off` no `permissions.yaml` desliga a regra e a proteção do `tasks.yaml`.
- Subagentes por papel (ADR-0038):
  - `aifw claude enable` instala em `.claude/agents/` os subagentes `aifw-explorer` (haiku, low, só leitura), `aifw-quick` (haiku, low), `aifw-executor` (sonnet, medium), `aifw-adversary` (opus, high) e `aifw-qa` (sonnet, high), guardando uma cópia editada em `.bak`. `aifw claude check` acusa subagente ausente ou desatualizado.
  - O caminho do avaliador de tarefas nomeia o subagente, e a skill delega pelo nome, sem passar `model`, para valer o modelo da definição.
  - A revisão independente de L2/L3 tem duas etapas: o adversário tenta provar que a mudança está errada e só reprova com um cenário concreto; sem achado provado, o QA confere a entrega e escreve o `Resultado:`. Uma terceira reprovação para a revisão e leva o caso à pessoa.
  - O adversário faz o eixo Spec e o QA o eixo Standards do `code-review`, sem lançar subagentes.
  - O hook reconhece o subagente pelo `agent_type`: aos revisores nega editar o projeto além do `independent-review.md` e rodar comando que escreve, commita ou muda o repositório. `git stash` sem argumentos ou com `-a`, `git tag -a` e `git reflog expire`/`delete` deixam de contar como leitura: as opções que só listam passam a ser definidas por subcomando.
  - Os revisores rodam programas que o hook não conhece (`python --version`, `python -m ruff check`, `cmp`), como o código opaco; programas que gravam ou apagam arquivos por natureza (`cp`, `mv`, `touch`, `mkdir`/`md`, `tee`, `rm`, `del`, `Remove-Item`, `xcopy`, `robocopy`...) e todo `find -exec` continuam negados a eles. A trava roda antes da política, então nega mesmo se a avaliação falhar.
  - `git config get` e `git remote get-url` contam como leitura; `git branch` e `git tag` com uma opção que altera (`-d`, `-m`, `-u`, `-a`...) em qualquer posição deixam de contar.
  - Editar `.claude/agents/aifw-*.md` pede confirmação, como a skill do AIFW; `aifw claude enable` continua instalando sem perguntar.
- Mais autonomia para o agente (ADR-0037):
  - Mudanças L2/L3 são aprovadas no chat: o agente apresenta o plano e roda `aifw spec request-approval <id>`, e o hook `UserPromptSubmit` grava a resposta "sim" da pessoa em `approval.md`. Qualquer outra resposta cancela o pedido, e só vale o pedido da mesma sessão. A aprovação de mudança não exige mais commit assinado. Enquanto o pedido está pendente, o agente fica congelado: o hook nega qualquer ferramenta até a resposta da pessoa.
  - O hook nega rodar `aifw-hook`, `python -m aifw.hooks` ou `claude -p` pelo shell, e editar `change.yaml`/`approval.md` (também por padrão de shell ou em outra árvore) pede confirmação. A proteção mira erro do agente, não um agente decidido a forjar a aprovação.
  - Publicação com `uv`, `poetry`, `hatch`, `flit`, `pdm`, `deno`, `dotnet nuget push`, `vsce` e `docker buildx build --push` passa a pedir confirmação, e `git send-pack` conta como push protegido.
  - Uma resposta com ressalva ("ok, mas não faça nada ainda") cancela o pedido de aprovação, e o hook avisa o agente; um "não" solto ("sim, não tenho objeções") não é ressalva, e "Pode sim" ou "Perfeito, pode seguir" aprovam. O pedido aceita opções antes do id (`--json`), outros lançadores (`py -m aifw`, `uv run`) e linhas novas; só o comando de verdade, não um `grep` que o cite, marca a sessão que pediu.
  - O commit só pede confirmação com um arquivo que, assinado, valeria como aprovação (Charter, adoção, impasse, waiver, break-glass) ou com a política alterada; o `change.yaml` aprovado, a evidência de `validate --write` e as specs do archive não pedem. `git commit && git push` de uma branch de trabalho roda numa linha só.
  - PR e comentário em PR, e ver o PR e os checks, rodam mesmo sem `github` na allowlist (com dados confidential o GitHub precisa estar nela; com restricted a escrita é negada). `gh api graphql` de leitura roda; uma mutation pede. Sem o HEAD do remoto, o motivo do pedido diz para rodar `git remote set-head origin --auto`.
  - Só ler o conteúdo de um arquivo de segredo é negado (inclusive `git --no-pager diff .env` e `git show HEAD:.env`); um comando que apenas cita ou escreve o arquivo (`echo .env >> .gitignore`, `cat .env.example > .env`) pede confirmação, e procurar o nome (`grep .env .gitignore`) roda.
  - `aifw secrets scan` deixa de apontar `.env.sample`, `.env.template` e `.env.dist`, que são modelos.
  - Roteamento e avaliador de tarefas sempre ligados: saem `aifw route activate`, `aifw assess activate` e `.aifw/assessor.yaml`.
  - `remoteMutation: branches`: push para branch de trabalho e PR sem confirmação; branch padrão, tags, force push, apagar branch remota e merge de PR pedem.
  - `externalServices.writes: allowlist`: escrita em serviço da allowlist sem confirmação.
  - Publicação de pacote sempre pede e é negada com dados confidential/restricted; leitura de segredos é negada; delegação a subagentes locais não pede.
  - O juiz do código opaco (ADR-0035) foi removido: `aifw assess judge`, o recurso `judge` e o hook assíncrono. Rode `aifw claude enable` para limpar o hook.
  - `spec archive` apaga a spec de uma capability que perde todos os requisitos.
  - Neste repositório: `opaqueCode: allow`, `remoteMutation: branches`, `writes: allowlist`.
- Modo ativo do avaliador de tarefas (ADR-0036; a ativação e a confirmação para Haiku saíram no ADR-0037): cada pedido chega ao agente com o caminho de execução, e se o serviço falhar o agente só recebe um aviso. `aifw claude enable` instala o hook de pedidos em primeiro plano.
- O avaliador de tarefas ignora mensagens automáticas da sessão (relatórios de subagentes, avisos de outras sessões, notificações): elas não são avaliadas nem enviadas ao serviço, e o relatório deixa de contá-las.

- O hook lê o código que um comando executa indiretamente, em `python/aifw/indirect.py` (ADR-0034). Antes, pôr um `git push` dentro de um script bastava para ele passar sem pergunta.
  - Scripts de shell, PowerShell e `.bat` (`bash x.sh`, `./x.sh`, `source x.sh`, `pwsh -File x.ps1`, `call x.bat`) são analisados como comandos; `uv run x.py`, `./x.py`, `python x` sem extensão e módulos do projeto em `python -m` seguem as regras do código inline.
  - Os scripts do `package.json` (`npm`, `pnpm`, `yarn`, `bun`, com `pre`, `post` e `--prefix`) e os comandos do `Makefile` (receitas, `;`, `$(shell ...)`, `!=`, variáveis expandidas, `-C` e `-f`) também são lidos.
  - Falha fechada: pedem confirmação, como código ilegível, arquivos em Perl, Ruby ou binários; scripts que ainda não existem ou que o mesmo comando altera; código da entrada padrão; `env -S`; `package.json` que não se lê; Makefile com `include`, funções do make ou variáveis do ambiente; e configurações do git que executam programas (`alias.*`, `core.hooksPath`, `diff.external`, `hook.*` e afins), por `git config`, `-c` ou `--config-env`.
  - Toda a pasta `.git/` é arquivo de controle, sem diferenciar maiúsculas; editar `.venv/`, `node_modules/` ou `.tox/` com as ferramentas de edição pede confirmação.
  - `timeout`, `nice -n`, `sudo -u` e `uv run --with` pulam os próprios valores antes de achar o programa.
  - Código carregado por opção ou variável também conta: `node -r ./x.js` lê o módulo; variáveis como `GIT_SSH_COMMAND`, `NODE_OPTIONS`, `BASH_ENV` e `npm_config_*` na linha ou em `export`, `--script-shell`, `script-shell` no `.npmrc` e `make SHELL=`, `--eval` ou `-e` pedem confirmação.
  - Para pedir menos confirmações: `make` lê só os alvos pedidos e seus pré-requisitos; valores comuns como `GIT_EDITOR=true` e `NODE_OPTIONS=--experimental-vm-modules` não perguntam; `source ~/.bashrc`, scripts `activate` e wrappers `./gradlew`/`./mvnw` commitados rodam sem leitura. `bun publish`, `gradle publish` e `mvn deploy` contam como publicação e `.husky/` como arquivo de controle.
  - Modelo de ameaças decidido no impasse `hook-indirect-code`: o hook protege contra erros do agente e caminhos óbvios, não é um sandbox; o resto fica como risco residual declarado no ADR.
- Escopo das aprovações (ADR-0025):
  - instalar pacote, programa ou projeto novo (inclusive `npx`, `uvx`, `winget` e `git clone`) e criar ou reescrever commits sempre pedem confirmação;
  - a allowlist não libera mais instalações;
  - neste repositório, `python/aifw/` deixou de ser caminho protegido.
- Opções `opaqueCode` (padrão `ask`) e `trustedPackages` em `permissions.yaml`. Neste repositório, `npx ctx7` roda sem perguntar.
- Uma aprovação do AIFW escondida em código que também roda programas passa a ser detectada.
- O cache de validação dos arquivos YAML inclui o hash do schema, então uma mudança de schema sempre valida de novo.
- Falhas repetidas contam só em sequência: um comando de teste que volta a passar zera a contagem. Isso vale para a sugestão de abrir impasse e para o gate `session-conformance`, que antes reprovava sessões longas por falhas de causas diferentes, já corrigidas.
- Os recursos de avaliação `context` e `intake` só acrescentam o campo `assessment` à saída quando estão ligados.
- Falhas aleatórias no Windows (WinError 6, "identificador inválido") corrigidas:
  - os subprocessos do AIFW recebem a própria entrada padrão. Antes, uma entrada herdada inválida fazia o `git` parecer ausente e zerava o piso de risco do diff;
  - os gates com `python` chamam o interpretador real por trás de atalhos como o `bin\python.exe` do instalador do Python. O atalho, rodando sem console, repassava entradas inválidas aos testes.
- Mais autonomia (ADR-0030):
  - opção `commits: allow` em `permissions.yaml`: criar e reescrever commits deixa de pedir confirmação, exceto com algum arquivo de controle alterado; push e commit com `-S` continuam pedindo. Ligada neste repositório;
  - delegar para o `haiku` só pede confirmação com mudança L3 ativa (depois, no ADR-0037, a delegação local deixou de pedir);
  - a mensagem sobre código ilegível sugere gravá-lo num arquivo `.py` ou `.js`, que o hook lê.
- `aifw assess eval --feature <recurso>` roda as suítes de `evals/assessment/` contra o modelo de decisão, com acertos, divergências e acertos por corte (ADR-0033). As perguntas são as mesmas do modo sombra.
- Gate `independent-review` (ADR-0033): lê a linha `Resultado:` do `independent-review.md` e falha sem ela ou com `reprovado`; no `validate --level`, sem mudança, aponta as mudanças L2/L3 ativas em vez de avisar que não há comando. Neste repositório o gate passou a ser hard.
- Avaliação automática das tarefas (ADR-0031): com o recurso `tasks` ligado, o hook `UserPromptSubmit` avalia cada pedido com 5 palavras ou mais (em segundo plano até o ADR-0037, que o pôs em primeiro plano); o registro marca `source: prompt`. `aifw claude enable` instala o novo hook.
- `aifw init` e `aifw claude enable` colocam `.aifw/runs/` e `.aifw/assessments/` no `.gitignore` do projeto. Antes, os registros de sessão, com os comandos rodados, podiam ir para o git.
- Menos confirmações falsas: `cut`, `tr`, `nl`, `basename`, `dirname` e `realpath` são leitura, e uma linha só com atribuição de variável (`L=x`) também. Cada confirmação pedida pelo hook fica registrada em `.aifw/runs/` (`tool: Ask`), para achar as que podem sair. Os registros de sessão e de avaliação não contam mais como arquivo de controle alterado num commit.
- Os testes deixam de falhar ao acaso no Windows com WinError 6: o pytest troca a entrada padrão e o identificador do Windows ficava apontando para a antiga, já fechada (`tests_python/conftest.py`).
- O hook trata o conteúdo de um heredoc como dado. Ele só é analisado como código quando alimenta um interpretador ou um shell, ou quando, sem aspas, expande `$(...)`.

### Adicionado

- Avaliador de tarefas em modo sombra (ADR-0023):
  - `aifw change assess` avalia risco, importância e complexidade com o `perplexity/pplx-decider-v1.2`, pelo OpenRouter, com piso de risco vindo do diff;
  - `aifw assess report` mostra as avaliações e os vereditos;
  - `aifw assess verdict` é a aprovação humana que registra se você concorda;
  - o início de sessão avisa quando há 50 avaliações.
- `openrouter` na tabela de domínios da allowlist e `spec.assessment` no manifesto.
- Impasse em modo sombra (ADR-0024):
  - `spec.assessment.features` liga cada avaliação;
  - com `impasse`, cada tentativa nova é comparada pelo Decider com as anteriores, para detectar a mesma estratégia escrita com outras palavras;
  - relatório e vereditos com `--feature impasse`.
- Seleção de contexto em modo sombra (ADR-0026):
  - com `context`, o `context select` informa os documentos que o Decider considera relevantes e as palavras não acharam, e os escolhidos só por uma palavra em comum;
  - na suíte de 20 tarefas, a cobertura foi de 42% para 82%.
- Respostas do intake em modo sombra (ADR-0027):
  - com `intake`, o `intake status` aponta as respostas do Charter vagas ou parciais, que viram perguntas da entrevista, sem bloquear a aprovação;
  - na suíte de 20 respostas, acertou fraca ou não fraca em todas.
- Rastreabilidade da spec em modo sombra (ADR-0028):
  - com `traceability`, o `spec analyze` aponta pares de requisito e cenário em que o cenário provavelmente não verifica o requisito, sem bloquear;
  - na suíte de 18 pares reais, acertou todos.
- Sinais dos catálogos de decisão em modo sombra (ADR-0029):
  - `decision recommend --suggest-signals [--context]` sugere os sinais de cada direcionador a partir do Charter e do pedido, mostrando o ranking que eles dariam;
  - o ranking oficial continua usando só `--signals`, que deixou de ser obrigatório;
  - na suíte, nenhum sinal sugerido contrariou o texto.

### Removido

- Remoção dos comandos sem uso (ADR-0047):
  - CLI: `aifw waiver`, `aifw break-glass`, `aifw eval` e `aifw gates check`, sem substituto; o argparse recusa o comando.
  - Hook: a liberação por break-glass e os waivers deixam de existir.
  - Gate `conformance` (remova-o de `.aifw/gates.yaml` se o projeto o copiou das receitas: ele chama `aifw eval`).
  - Os caminhos `.aifw/waivers/` e `.aifw/break-glass/` deixam de ser arquivos de controle.

## 0.4.1 — 2026-10-15

Fecha os itens em aberto das auditorias (ADR-0022).

### Adicionado

- `aifw secrets scan --history`, que lê as linhas adicionadas em todos os commits.
- O hook lê o arquivo de um script Python ou JavaScript chamado diretamente (`python publicar.py`).
- Delegação: o hook lê o modelo da definição do subagente e pede confirmação para sessões na nuvem.

### Alterado

- O Stop ignorado fica registrado. `runs show` separa achados de notas, e `session-conformance` passa a ser hard nas receitas.
- `route explain` usa a policy gravada; com assinatura exigida, a ativação de roteamento só vale assinada.
- O `init` ajusta a receita de gates ao gerenciador de pacotes e às ferramentas declaradas no projeto.
- O cache de validação fica em `~/.cache/aifw/`. Valores desconhecidos na política de permissões pedem confirmação.

### Removido

- `permissions.validate_delegation`, substituída pelos hooks, que valem dentro dos subagentes.

## 0.4.0 — 2026-10-11

Claude Code passa a ser o host de referência, ativado por projeto, e a validação deixa de poder parecer verde sem evidência.

### Adicionado

- `aifw claude install|enable|check`, comando `/aifw new|adopt` e skill de projeto `aifw-workflow` (ADR-0014, ADR-0016).
- Hook `aifw-hook` para PreToolUse, PostToolUse, PostToolUseFailure, Stop e SessionStart (ADR-0015, ADR-0018):
  - aplica permissões, impasses, arquivos de controle, MCP, delegação a subagentes, `dataClassification` e break-glass;
  - registra a sessão em `.aifw/runs/`, bloqueia a conclusão com código não verificado e sugere abrir impasse após falhas repetidas;
  - informa intake, mudanças ativas e impasses ao abrir a sessão.
- `aifw validate --change <id> --write`, com artefatos exigidos por nível e relatório com digest; `spec archive` exige esse relatório atual (ADR-0017).
- `aifw impasse open|attempt|status|review|decide|revalidate`.
- `aifw waiver add|list`, `aifw break-glass grant|list`, `aifw intake set`, `aifw template list|copy`, `aifw runs show`, `aifw change classify --diff`.
- Receitas de gates aplicadas no `init` para os profiles Python, Web e Flutter (com detecção de FVM).
- `aifw doctor` informa a integração com o Claude Code quando roda num projeto.
- Leitura real de comandos de shell no hook (`aifw.shell`): aspas, separadores, wrappers, opções globais do git e `bash -c`; código ilegível pede confirmação (ADR-0019).

### Alterado

- `intake status` só é `complete` com o Charter aprovado e inalterado (`charterApproved`).
- A allowlist de serviços externos vem só de `aifw.yaml` (`spec.externalAllowlist`); `externalServices.allowlist` em `permissions.yaml` ficou obsoleta.
- Roteamento usa haiku/sonnet/opus; a policy volta a `recommendation-only` até nova avaliação.
- Gates com `python` ignoram o atalho da Microsoft Store e usam o interpretador do AIFW.
- Git passa a ser dependência obrigatória.
- Comandos de aprovação só rodam no terminal da pessoa que aprova, com o id do projeto digitado; o shell do agente é recusado (ADR-0019).
- Teste com saída escondida por `|`, `;`, `||` ou `&` não conta como verificação.
- Hooks de projeto rodam no bash e, sem o AIFW instalado, explicam como instalar em vez de falhar sem mensagem.
- Waivers, break-glass, Charter, `change.yaml`, registros de sessão e qualquer `.claude/settings*.json` passam a ser protegidos pelo hook (ADR-0020).
- O Stop compara o estado do git e só aceita o executor de testes de fato como verificação.
- O leitor de shell cobre `cmd /c`, `powershell -Command`, `Start-Process`, `xargs`, `python -c`, aliases do git, publicação, acesso remoto e instalação de pacotes.
- `aifw secrets scan` e gates `secret-scan` e `session-conformance` nos scaffolds; leitura de arquivos de segredo pede confirmação.
- Modo opcional `approvals.requireSignedCommit`: aprovações só valem em commit assinado.
- O leitor de shell analisa `$(...)`, crases e blocos `{ }`; programa vindo de variável, `Invoke-Command` e `.` pedem confirmação; `printenv`/`env`/`set` são leitura de segredo; `git commit -S` pede confirmação (ADR-0021).
- Menos confirmações sem reabrir brechas: blocos `{ }` têm o conteúdo analisado, `python -c`/`node -e` são lidos pelo que fazem, e escrita externa fora da allowlist pede confirmação em vez de ser negada (exceto dados `confidential`/`restricted`).
- `script -c` é analisado; `expect`, `unbuffer`, `socat`, `winpty` e `script` sem comando pedem confirmação, fechando aprovação por terminal falso no Linux.
- `uv sync` é liberado; `pip install`, `npm install` e `uv add` pedem confirmação.
- Allowlist casa por domínio, com `serviceDomains` editável; Grep e Glob passam pelo hook; `protectedPaths` no `permissions.yaml`.
- Modo de commit assinado cobre também adoção e decisões de impasse; uso de break-glass é registrado.
- O hook só carrega o validador de schemas para conteúdo ainda não validado (cerca de 300 ms em vez de 650 ms); `aifw claude enable` guarda backup de uma skill de projeto editada.
- Registros de sessão com mais de 30 dias são apagados; `aifw claude check` detecta o `/aifw` global desatualizado; schemas são carregados uma vez por processo.

### Removido

- Integração Pi (`extensions/aifw.ts`, `aifw-pi-bridge`, adapter) e Codex (templates e guia).
- `aifw handoff codex` e `aifw principle review`; a entrevista do intake usa a skill `grilling` e a revisão de princípios usa `code-review` (ADR-0013).
