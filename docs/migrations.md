# Versionamento e migrations

Cada `aifw.yaml` fixa `frameworkVersion`; `latest`, ranges e atualização silenciosa são inválidos.

## Atualização

1. ler release notes e breaking changes;
2. criar Change Case — L2 por padrão, L3 se core/Constitution/security mudar;
3. gerar checkpoint e plano de rollback;
4. executar migration explícita em branch/worktree;
5. regenerar o PROJECT_MAP;
6. atualizar schemas/templates/ADRs necessários;
7. executar testes e a matriz Windows/Linux;
8. aprovar e atualizar `frameworkVersion` somente após evidência.

## Regras

- migration é idempotente ou detecta que já foi aplicada;
- nunca sobrescreve decisão humana sem conflito explícito;
- mantém backup/checkpoint recuperável;
- dry-run lista arquivos e alterações;
- falha parcial deixa instrução de recovery;
- downgrade só é prometido quando testado.

Aprendizado de um projeto vira default apenas por RFC/ADR, evidência em contextos diferentes e aprovação. Até lá permanece project rule.

## v0.5.0 → v0.6.0: remoção de `audit` e `instructions`

Esta versão tira dois comandos que se sobrepunham a outros ou nunca foram usados (ADR-0058). Consulte o [CHANGELOG](../CHANGELOG.md).

1. `aifw audit` saiu, sem alias. Use `aifw map check` para o estado do `PROJECT_MAP` e `aifw adopt analyze --json` para a descoberta; o argparse recusa o comando antigo.
2. `aifw instructions build` e `aifw instructions check` saíram, junto com o modelo de instruções do projeto.
3. Saiu o gate `instructions-integrity`. Se o seu `.aifw/gates.yaml` o tem, remova-o: sem o gate embutido, com `enforcement: hard` o `aifw validate` o trata como gate sem resultado (`not-run`) e bloqueia; com `enforcement: audit` vira só aviso. Em ambos os casos, remova o gate de `.aifw/gates.yaml`.
4. Os blocos `<!-- aifw:instructions -->` já gerados em `AGENTS.md` e `CLAUDE.md` ficam como texto comum do projeto. Podem ser apagados à mão; nada os atualiza mais.
5. Rode `aifw claude enable` para atualizar a skill e `aifw resolve build` e `aifw map build` para regenerar a policy e o mapa.

## v0.1.x → v0.2.0

Esta migração adiciona contratos executáveis de capability specs e o baseline brownfield. Ela não reorganiza nem modifica o código da aplicação.

1. crie branch/worktree ou checkpoint recuperável;
2. atualize o pacote AIFW e execute `uv run --no-sync python -m pytest` + `uv run --no-sync python -m build --no-isolation` na origem instalada;
3. crie, sem sobrescrever conteúdo existente:
   - `.aifw/specs/current/`;
   - `.aifw/changes/active/`;
   - `.aifw/changes/archive/`;
   - `.aifw/adoption/`;
4. adicione `.aifw/specs/current/` às fontes de verdade de `.aifw/catalog.yaml`;
5. para `projectType: existing`, execute `adopt analyze --write`, revise, `adopt apply` e `adopt approve`;
6. documente o baseline comportamental confirmado como `CapabilitySpec` quando houver evidência suficiente;
7. fixe `frameworkVersion: 0.2.0` em `aifw.yaml`;
8. execute `aifw resolve build`, `aifw map build`, `aifw intake status`, `aifw map check` e os gates proporcionais ao impacto.

Se qualquer etapa falhar, preserve o relatório e restaure manifesto, catálogo, lock e mapa a partir do checkpoint. Não apague capability specs já revisadas: elas podem permanecer como documentação enquanto a automação volta à v0.1.

## Correções de integridade do lifecycle v0.2

Antes de promover mudanças ativas, consolide arquivos duplicados da mesma capability, preencha títulos vazios e forneça arquivos de evidência para artefatos `passed`. Gates ligados por `checkedBy` precisam estar `passed`; revise observações de auditoria que tenham sido registradas como compromissos obrigatórios. Revalide a existência do registro de aprovação L3. Nenhum arquivo histórico é reescrito automaticamente.

O archive pode retornar `cleanupPending` após commit bem-sucedido: preserve current e archive, confira o caminho da transação e remova somente o resíduo verificado. Não restaure backups parcialmente removidos nem repita o archive. Veja ADR-0010.

## v0.4.0 → v0.4.1

Fecha os itens em aberto das auditorias (ADR-0022). Consulte o [CHANGELOG](../CHANGELOG.md).

1. Reinstale o CLI (`uv tool install --force <pasta-do-aifw>`) e, no projeto, rode `aifw claude enable`.
2. Fixe `frameworkVersion: 0.4.1` em `aifw.yaml` e rode `aifw resolve build` e `aifw map build`.
3. Para reprovar sessões que ignoram o Stop ou repetem falhas sem impasse, mude `session-conformance` para `enforcement: hard` em `.aifw/gates.yaml`.
4. Rode `aifw secrets scan --history` uma vez para conferir o histórico do git.
5. Scripts que chamam outros programas (`subprocess`) passam a pedir confirmação quando o agente os roda.

## v0.3.0 → v0.4.0

Esta versão troca o host de referência para o Claude Code e endurece a validação. Consulte o [CHANGELOG](../CHANGELOG.md).

1. Inicialize git no projeto, se ainda não houver: `git init`.
2. Reinstale o CLI (`uv tool install --force <pasta-do-aifw>`) e rode `aifw claude install`.
3. No projeto, rode `aifw claude enable` para gravar os hooks e a skill `aifw-workflow`; abra uma nova sessão do Claude Code.
4. Fixe `frameworkVersion: 0.4.0` em `aifw.yaml` e rode `aifw resolve build` e `aifw map build`.
5. Mova a allowlist de `.aifw/permissions.yaml` (`externalServices.allowlist`) para `spec.externalAllowlist` em `aifw.yaml`. O hook só lê a do manifesto.
6. Se `.aifw/gates.yaml` tiver gates sem `command`, configure-os ou remova-os (o `aifw waiver` saiu na ADR-0047). Para comparar, as receitas ficam em `profiles/*/gates*.yaml`.
7. Se o Charter estiver em `draft`, `intake status` deixa de dizer `complete`: revise e rode `aifw intake approve`.
8. Antes de arquivar uma mudança ativa, rode `aifw validate --change <id> --write`. Em L2 e L3, crie os artefatos que o comando apontar como ausentes.
9. Pare de usar `aifw handoff codex` e `aifw principle review`, que foram removidos. A extensão Pi e o pacote `aifw-pi-bridge` também saíram; remova a instalação no Pi, se existir.

10. Acrescente os gates `secret-scan` e `session-conformance` ao `.aifw/gates.yaml` (veja as receitas em `profiles/`) e rode `aifw secrets scan`.
11. Se o projeto instala pacotes, publica ou acessa servidores pelo agente, decida se inclui `remote-host` em `spec.externalAllowlist`. A partir da ADR-0025, instalações sempre pedem confirmação, e `package-registry` na allowlist não muda isso.

Nenhum arquivo é reescrito automaticamente, e os registros já arquivados continuam válidos.

## v0.4.1 → v0.5.0

Esta versão troca a execução por subagentes de papel e tira comandos e arquivos de controle de waiver e break-glass. Consulte o [CHANGELOG](../CHANGELOG.md).

1. Reinstale o CLI (`uv tool install --force <pasta-do-aifw>`), fixe `frameworkVersion: 0.5.0` em `aifw.yaml` e rode `aifw resolve build` e `aifw map build`.
2. Saem `aifw waiver`, `aifw break-glass`, `aifw eval` e `aifw gates check`, sem substituto; o argparse recusa o comando.
3. Sai o gate `conformance`. Se o seu `.aifw/gates.yaml` o copiou das receitas, remova-o: ele chama `aifw eval`, que não existe mais.
4. Os caminhos `.aifw/waivers/` e `.aifw/break-glass/` deixam de ser arquivos de controle. Podem ser apagados; nada os lê.
5. A chave `breakGlass` do `.aifw/permissions.yaml` pode ficar (é ignorada) ou ser apagada.
6. Um gate que um waiver cobria agora reprova de verdade.
7. Grants de break-glass ativos deixam de valer no mesmo instante: o hook volta a pedir confirmação.
8. Saem também `aifw route activate`, `aifw assess activate`, `aifw assess judge` e `.aifw/assessor.yaml` (ADR-0037): o roteamento e o avaliador de tarefas ficam sempre ligados.
9. Rode `aifw claude enable` para atualizar a skill, os subagentes e os hooks.

## v0.5.0 → v0.6.0

Consulte o [CHANGELOG](../CHANGELOG.md). As seções com este mesmo título detalham cada mudança.

1. Reinstale o CLI (`uv tool install --force <pasta-do-aifw>`), fixe `frameworkVersion: 0.6.0` em `aifw.yaml` e rode `aifw map build`.
2. Ignore, nas seções desta versão, os passos que pedem `aifw resolve build`: o comando saiu.
3. Rode `aifw claude install` uma vez e `aifw claude enable` em cada projeto, e abra uma nova sessão.

## v0.5.0 → v0.6.0: remoção de `route`

Esta versão tira os comandos de roteamento FAST/WORK/BRAIN (ADR-0062). Consulte o [CHANGELOG](../CHANGELOG.md).

1. Saem `aifw route explain`, `aifw route status` e `aifw route eval`, sem substituto; o argparse recusa o comando. Tire as chamadas de scripts e de CI.
2. `.aifw/routing.yaml` deixa de ser lido e de ser arquivo de controle. Fica inerte nos projetos adotados e pode ser apagado; `aifw init` já não o cria.
3. A classe do modelo vem do avaliador de tarefas e dos subagentes por papel (ADR-0048). `aifw change classify` segue igual, inclusive `suggestedRoute` e `--complexity`.
4. A regra `routing.eval-before-automation` vira `delegation.capability-ceiling`; rode `aifw resolve build`.
5. Rode `aifw claude enable` para atualizar a skill.

## v0.5.0 → v0.6.0: remoção dos catálogos

Esta versão remove os catálogos de decisão e de princípios (ADR-0061). Consulte o [CHANGELOG](../CHANGELOG.md).

1. Pare de usar `aifw decision list`, `aifw decision recommend`, `aifw decision approve` e `aifw principle list`. O argparse recusa os comandos. Uma decisão nova vira uma ADR em `docs/decisions/`.
2. `.aifw/decisions/` e `.aifw/decision-cases/` continuam no lugar. O hook segue protegendo os registros já aprovados em `.aifw/decisions/`.
3. A chave `decisions` em `spec.assessment.features` do `aifw.yaml` é ignorada e pode ser apagada. O arquivo `.aifw/assessments/decisions.jsonl`, se existir, fica sem leitor.
4. `aifw assess verdict --feature decisions` passa a recusar o valor.
5. As pastas `decision-catalogs/` e `principle-catalogs/` e os schemas `decision-catalog`, `principle-catalog`, `decision-record` e `decision-case` saem do pacote. Um profile com `decisions/` próprio fica sem leitor.
6. Rode `aifw claude enable` para atualizar a skill e o subagente `aifw-qa`: o eixo Standards usa os padrões documentados do repositório e a lista de smells da skill `code-review`.

Nenhum arquivo é reescrito automaticamente.

## v0.5.0 → v0.6.0: remoção dos perfis `flutter-mobile` e `web-ts`

Perfis `flutter-mobile` e `web-ts` removidos (ADR-0060): tire-os de `spec.profiles` do `aifw.yaml` e configure os gates em `.aifw/gates.yaml`. `--flutter` e `--web` saem do `init`. Rode `aifw resolve build` e `aifw map build` depois.

## v0.5.0 → v0.6.0: remoção de `context select`

Esta versão tira `aifw context select` e a avaliação `context` do modo sombra (ADR-0065). Consulte o [CHANGELOG](../CHANGELOG.md).

1. `aifw context select` sai, sem substituto; o argparse recusa o comando. Tire as chamadas de scripts e de CI. Para achar documentação relevante, use o graphify ou leia `docs/` e `PROJECT_MAP.md`.
2. `aifw context index` e `aifw context check` seguem iguais, e o gate `context-integrity` também.
3. A chave `context` em `spec.assessment.features` do `aifw.yaml` é ignorada e pode ser apagada. `.aifw/assessments/context.jsonl` e `context-verdicts.jsonl`, se existirem, ficam sem leitor.
4. `aifw assess report|verdict --feature context` passa a ser recusado.
5. Rode `aifw claude enable` para atualizar a skill.

## v0.5.0 → v0.6.0: cortes e decisões da auditoria

Esta versão corta recursos sem leitor e fixa três comportamentos (ADR-0076). Consulte o [CHANGELOG](../CHANGELOG.md). A partir daqui, as notas acima que pedem `aifw resolve build` valem sem esse passo.

1. `aifw resolve build` e `aifw resolve check` saem, sem substituto. `.aifw/effective-policy.json` e `.aifw/framework.lock.yaml` ficam sem leitor e podem ser apagados.
2. `aifw context index --write` sai; `context index` e `context check` só conferem referências. `.aifw/context-index.json` fica sem leitor e pode ser apagado.
3. `approvals.requireSignedCommit` em `.aifw/permissions.yaml` é ignorada e pode ser apagada.
4. Em `spec.assessment.features`, só `tasks` vale; `impasse`, `intake` e `traceability` são ignorados e podem ser apagados. `aifw assess report|verdict --feature` só aceita `tasks`. `spec.assessment.mode` aceita `"on"` (com aspas); `shadow` continua valendo.
5. Projeto já criado mantém o `enforcement` gravado do gate `independent-review`; para bloquear revisão reprovada, mude-o para `hard` em `.aifw/gates.yaml`.
6. Rode `aifw claude enable` para atualizar a skill.

## v0.5.0 → v0.6.0: proteções do hook

O hook passa a negar a leitura de mais arquivos de credenciais e a exibição de variáveis com nome de segredo, a pedir confirmação em mais deploys e a julgar o push pela pasta e pela branch em que ele roda (ADR-0093). Nenhuma chave de configuração muda.

1. Reinstale o CLI (`uv tool install --force <pasta-do-aifw>`) e rode `aifw claude enable` em cada projeto.
2. Para saber se uma variável existe, use `${X:+sim}` no bash.
3. Se o projeto usa `externalServices.writes: denied`, liste em `mcpServers.deny` ou `ask` os conectores MCP que escrevem.

## v0.5.0 → v0.6.0: o hook pede menos

O hook deixa de pedir confirmação para instalar pacote, programa ou projeto (`git clone` incluído), para excluir arquivo do AIFW, para escrita em localhost, para nome de rede em código Python ou JavaScript, para `git push --force-with-lease` numa branch de trabalho (com `remoteMutation: branches`) e para commit na mesma linha de outros comandos (com `commits: allow`) (ADR-0090). Excluir a pasta raiz do projeto, uma que a contenha ou as pastas `.aifw` e `.claude` inteiras (do projeto ou da home) continua pedindo, e o que um executor de pacote roda (`npx vercel --prod`) é julgado como o comando direto.

1. Para continuar confirmando instalações, acrescente `installs: ask` a `.aifw/permissions.yaml`; `trustedPackages` só vale com ele. Um `aifw` antigo recusa a chave `installs`, então atualize a instalação antes.
2. Reinstale o CLI (`uv tool install --force <pasta-do-aifw>`) e rode `aifw claude enable` em cada projeto.

## v0.5.0 → v0.6.0: documentos no intake e cortes

Esta versão acrescenta o campo `documents` ao Charter, o gate `project-documents` e corta modelos e comandos (ADR-0088). Consulte o [CHANGELOG](../CHANGELOG.md).

1. Atualize o `aifw` (`uv tool install --force .` ou a atualização automática) antes de responder `documents`, em toda máquina e CI que leia o projeto: uma versão antiga recusa o Charter com o campo.
2. Rode `aifw claude install`, porque o comando global `/aifw` mudou, e `aifw claude enable` em cada projeto para atualizar a skill.
3. `aifw intake status` passa a perguntar por `documents` mesmo em Charter já aprovado, que continua aprovado. Responder reabre o Charter: aprove-o de novo.
4. Projetos já criados não ganham o gate sozinhos. Para ligá-lo, acrescente a `gates` em `.aifw/gates.yaml`:

   ```yaml
   - id: project-documents
     enforcement: audit
     levels: [L1, L2, L3]
   ```

5. `aifw assess report` e `aifw assess verdict` saem, sem substituto. As avaliações continuam em `.aifw/assessments/shadow.jsonl`; `verdicts.jsonl`, se existir, fica sem leitor.
6. Saem os modelos `spec.md`, `technical-plan.md`, `constitution.md`, `capability-spec.yaml`, `project-charter.yaml`, `impasse.yaml` e `policy-set.yaml`. Cópias já feitas no projeto ficam como estão.

## v0.5.0 → v0.6.0: skill com arquivos de apoio

Esta versão divide a skill `aifw-workflow` em um `SKILL.md` curto e quatro arquivos em `references/`, e o hook passa a exigir a leitura deles (ADR-0079). Consulte o [CHANGELOG](../CHANGELOG.md).

1. Rode `aifw claude enable` em cada projeto. Sem isso, os arquivos não existem e o hook nega chamar um revisor, `aifw spec new|request-approval|archive`, `gh pr create` (com `spec.multica`) e `aifw impasse open`, com o comando que corrige no motivo.
2. Uma cópia editada de qualquer um dos cinco arquivos vai para `<arquivo>.bak`; o `enable` lista as da pasta `references/` em `referenceBackups`. Regras que você acrescentou ao `SKILL.md` antigo precisam ser levadas ao arquivo certo.
3. `aifw claude check` acusa o arquivo ausente ou diferente do template; `aifw claude disable` apaga os intactos e a pasta `references/` vazia.
4. Abra uma nova sessão depois de habilitar.

## v0.5.0 → v0.6.0: mapa do projeto no intake

Esta versão exige docs/project-blueprint.md no intake (ADR-0091). Consulte o [CHANGELOG](../CHANGELOG.md).

1. Atualize o `aifw` e rode `aifw claude install` e `aifw claude enable`.
2. Todo intake completo volta a incompleto até o mapa ser escrito. É só um aviso no início da sessão: o Charter aprovado continua aprovado e escrever o mapa não pede nova aprovação.
3. `aifw intake approve` passa a falhar com `NOT_READY` sem o mapa preenchido: quem roda o comando em script precisa do arquivo antes.
4. Se o projeto já tem um docs/project-blueprint.md com outro uso, o intake o mostra como `invalid`: mova o arquivo para outro nome. Se a adoção foi feita com ele no repositório, o arquivo sai dos fatos da descoberta: numa adoção ainda não aprovada `adopt status` fica `stale` (rode `aifw adopt analyze --write`); numa aprovada ele só aparece em `removed` (ADR-0095).

## v0.5.0 → v0.6.0: o hook nega a ação, não a menção

O hook nega menos em três regras (ADR-0096). Consulte o [CHANGELOG](../CHANGELOG.md).

1. Atualize o `aifw` (`uv tool install --force .`) e rode `aifw claude enable` em cada projeto, para os revisores e a skill receberem os textos novos.
2. Não há dado nem configuração a migrar.

## v0.5.0 → v0.6.0: saem `opaqueCode` e `changeScope`

Código que o hook não lê roda sem pedir, e editar fora dos `paths` do plano não pede (ADR-0105). Consulte o [CHANGELOG](../CHANGELOG.md).

1. Atualize o `aifw` (`uv tool install --force .`) e rode `aifw claude enable` em cada projeto.
2. As chaves `opaqueCode` e `changeScope` do `.aifw/permissions.yaml` continuam aceitas e são ignoradas. Não há dado nem configuração a migrar.

## v0.5.0 → v0.6.0: o graphify sem os arquivos do AIFW

O grafo deixa de incluir os arquivos da ferramenta (ADR-0103). Consulte o [CHANGELOG](../CHANGELOG.md).

1. Atualize o `aifw` (`uv tool install --force .`) e rode `aifw claude enable` em cada projeto: com o graphify no PATH, um grafo existente é refeito quando o comando acrescenta linhas ao `.graphifyignore`. Se as linhas já vieram pelo git, rode `graphify update . --force` para tirar os nós antigos na hora.
2. Versione o `.graphifyignore`.
3. Rode `aifw claude install` e cole de novo a saída de `aifw claude projects` no Claude Projects.

## v0.5.0 → v0.6.0: a política de permissões vale como autorização

A Constitution §9 e `safety.destructive-human-approval` mudam (ADR-0111). A política padrão não libera apagar dados em banco remoto, force push sem lease, apagar branch remota, mudar a branch padrão nem deploy de produção; só a pessoa muda isso. `remoteMutation: autonomous` é escolha da pessoa, e `--force-with-lease` em branch de trabalho roda. Com dados `confidential` ou `restricted`, o projeto só escreve em serviço externo da allowlist e não publica; push e deploy seguem as próprias chaves da política. O hook aplica estas regras aos comandos que reconhece; nos outros, elas continuam valendo para o agente. Projeto existente não precisa mudar nada: o `permissions.yaml` antigo continua válido.

1. Para confirmar escrita externa e publicação, use `externalServices.writes: human-approval`; `denied` nega as duas.
2. Para negar o deploy de produção, grave `productionDeployment: denied`.
3. O hook passa a negar mais casos: `DROP`/`TRUNCATE` em qualquer comando que não seja citação, `DELETE` em `bq`, `snowsql`, `heroku pg:psql`, `mycli`, `sqlplus` e `cockroach`, segredo mostrado na tela, `git commit -F` com segredo junto de push, escrita na API do GitHub com o host em variável, `gh pr close -d` (`--delete-branch`), `vercel --target=production`, `vercel promote`, `vercel rollback`, `netlify deploy -p`, `bq rm`, `firebase firestore:delete` e `database:remove` e `gcloud spanner` ou `firestore ... delete`, e teste que grava arquivo durante impasse.

## v0.5.0 → v0.6.0: o hook libera ou nega

O hook deixa de parar a tarefa para perguntar (ADR-0108). Consulte o [CHANGELOG](../CHANGELOG.md).

1. Atualize o `aifw` (`uv tool install --force .`) e rode `aifw claude enable` em cada projeto.
2. Push na branch padrão, merge e os demais casos de Git e GitHub passam a ser negados com `remoteMutation: branches`. Para voltar a ser perguntado, use `human-approval`, que também passa a perguntar no push de branch de trabalho.
3. Escrita em serviço fora da allowlist e publicação passam a rodar. Para confirmar as duas, use `externalServices.writes: human-approval`; `denied` nega as duas.
4. Apagar em banco de dados remoto e enviar arquivo de segredo passam a ser negados.
5. Projeto já criado mantém o `productionDeployment` que tem. Projetos novos nascem com `denied`; para o mesmo num projeto existente, grave o valor em `.aifw/permissions.yaml`.

## v0.5.0 → v0.6.0: conferência do mapa e linha `Mapa:`

Esta versão confere o conteúdo do mapa antes da aprovação do intake e o cobra na revisão (ADR-0101). Consulte o [CHANGELOG](../CHANGELOG.md).

1. Atualize o `aifw` (`uv tool install --force .`) e rode `aifw claude enable` em cada projeto.
2. Antes da próxima aprovação do intake é preciso a conferência do `aifw-qa` em `.aifw/intake-review.md`: sem ela `aifw intake approve` falha com `NOT_READY`, também em script. Charter já aprovado continua aprovado.
3. Mudança L2/L3 em andamento num projeto com docs/project-blueprint.md precisa da linha `Mapa:` no `independent-review.md`, senão o gate `independent-review` falha.

## v0.5.0 → v0.6.0: aprovação do intake no chat e gate de testes pela stack

O intake e a adoção passam a ser aprovados com um "sim" no chat (ADR-0102). Consulte o [CHANGELOG](../CHANGELOG.md).

1. Atualize o `aifw` (`uv tool install --force .`) e rode `aifw claude install` e `aifw claude enable` em cada projeto.
2. Projeto já inicializado não ganha o comando do gate `tests` sozinho: se ele está sem `command` em `.aifw/gates.yaml`, grave o comando do projeto.
