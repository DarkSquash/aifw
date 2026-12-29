# Como usar o AIFW

Documentação existente e instruções para agentes: [inventário e consistência](docs/context-intelligence.md).

Guia do AIFW v0.5.0. O núcleo e a CLI usam Python 3.11+, sem Node.js. O agente executa os comandos; o humano fornece contexto, revisa propostas e aprova decisões.

## Preparar o ambiente

Para usar o AIFW em outro projeto, instale-o a partir da pasta do AIFW, com uv instalado:

```powershell
uv tool install .
aifw claude install
aifw --version
```

`aifw claude install` coloca o comando `/aifw` e a skill `my-style` (estilo de código do dono) no Claude Code e registra o hook das [skills obrigatórias](#skills-obrigatórias). Ele não liga o AIFW sozinho: o AIFW só é habilitado num projeto quando você digita `/aifw new` ou `/aifw adopt`.

Também é possível instalar com `python -m pip install .`.

## Desenvolver o próprio AIFW

Na pasta do AIFW, com uv instalado:

```powershell
uv sync --locked --extra dev
uv run --no-sync python -m pytest -q -n auto
uv run --no-sync aifw --version
```

No ambiente virtual deste checkout, o executável Windows é `.venv/Scripts/aifw.exe`. Ative o ambiente ou use o caminho absoluto ao trabalhar em outro projeto.

Antes de enviar uma mudança, ou depois de atualizar o checkout:

```powershell
uv run --no-sync python scripts/generate_cli_reference.py --check
uv run --no-sync python -m build --no-isolation
```

Se usar uma instalação separada, reinstale o wheel recém-gerado nela. A instalação local não publica o pacote em nenhum serviço.

## Integração com Claude Code

Na pasta do projeto, abra o Claude Code e digite `/aifw new` (projeto do zero) ou `/aifw adopt` (projeto existente). O hook, a skill `aifw-workflow` e os subagentes por papel (`.claude/agents/aifw-*.md`) ficam gravados em `.claude/` do próprio projeto. Veja [instalação e uso no Claude Code](docs/claude-code.md).

## Skills obrigatórias

`aifw claude install` cria `~/.claude/skill-packs.yaml` (só se não existir) e registra o hook de usuário do comando `aifw-skills`, que vale em qualquer projeto, com ou sem `aifw.yaml` (ADR-0100). No início da sessão ele mostra a tabela; antes de editar um arquivo ou rodar um comando coberto, a sessão ou o subagente precisa ter carregado as skills do pacote; ao delegar a um subagente que edita, o pedido precisa da linha `Skills: a, b` ou `Skills: nenhuma (motivo)`.

- Editar a tabela: o arquivo é seu e o aifw não o sobrescreve. Depois de mudar os `commands` de um pacote, rode `aifw claude install`.
- Desligar: `enabled: false` vale na hora; o próximo `aifw claude install` tira o hook do `~/.claude/settings.json`.
- Limites: o hook prova que a skill foi carregada, não que foi seguida; arquivo escrito pelo terminal não é visto; o pedido do subagente é lido da transcrição, formato interno do Claude Code (se não puder ser lido, nada é cobrado dele); comando `/skill` digitado por você não conta como carregado; na terceira tentativa com o mesmo motivo o passo é liberado. Arquivo na pasta temporária do sistema não é cobrado; negações iguais em menos de 5 segundos contam como uma.

## Skills, plugins e MCPs

Instale tudo no escopo do usuário (vale para todos os projetos). Skills usam o [CLI `skills`](https://github.com/vercel-labs/skills); plugins usam o comando `/plugin` dentro do Claude Code. Se `claude-plugins-official` não estiver disponível, rode antes `/plugin marketplace add anthropics/claude-plugins-official`.

### Obrigatórios

| Item | Para quê | Instalação |
| --- | --- | --- |
| Python 3.11+, [uv](https://docs.astral.sh/uv/), Claude Code | executar o CLI e o agente | instaladores oficiais |
| [Git](https://git-scm.com/) | o AIFW usa o git para saber quais arquivos fazem parte do projeto (respeitando o `.gitignore`) e para derivar sinais de risco do diff; o `/aifw` roda `git init` se o projeto ainda não tiver | instalador oficial |
| CLI do AIFW | `aifw`, `aifw-hook`, `aifw-skills`, o comando `/aifw` e a skill `my-style` | `uv tool install <pasta-do-aifw>` e `aifw claude install` |
| `grilling` | entrevista do intake | ver comando abaixo |
| `code-review` | revisão do diff contra os padrões documentados do repositório | ver comando abaixo |
| `setup-matt-pocock-skills` | o `code-review` exige `docs/agents/issue-tracker.md`, criado por ela; rode `/setup-matt-pocock-skills` uma vez por projeto | ver comando abaixo |
| `handoff` | passar o trabalho para outra sessão | ver comando abaixo |

```bash
npx skills add mattpocock/skills --skill grilling --skill code-review --skill setup-matt-pocock-skills --skill handoff -g -a claude-code -y
```

Sem essas skills o AIFW funciona, mas a entrevista e a revisão ficam manuais.

As skills dos pacotes `required` do `~/.claude/skill-packs.yaml` também devem ser instaladas: o hook só cobra as instaladas, então uma que falta passa sem ser carregada e só aparece no aviso do início da sessão ("Skills exigidas não instaladas, que o hook não cobra"). São `my-style` (vem com o `aifw claude install`), `writing-for-agents`, `pr`, `writing-plans`, `architecture-decision-records`, `openapi-spec-generation`, `supabase-postgres-best-practices` e, em telas, `ui-ux-pro-max`, `impeccable`, `modern-web-guidance` e `web-design-guidelines`. Os comandos estão nas tabelas abaixo. Se um pacote não serve aos seus projetos, desligue-o no `skill-packs.yaml`.

### Recomendados

**Fluxo e qualidade**

| Item | Para quê | Instalação |
| --- | --- | --- |
| superpowers (parte) | ideias, planos, TDD, resposta a revisão, tarefas em paralelo e criação de skills | `npx skills add obra/superpowers --skill brainstorming --skill writing-plans --skill writing-skills --skill receiving-code-review --skill test-driven-development --skill dispatching-parallel-agents -g -a claude-code -y` |
| ponytail | menor mudança completa, sem código especulativo | `/plugin marketplace add DietrichGebert/ponytail` e `/plugin install ponytail@ponytail` |
| graphify | grafo do código para projetos grandes; o `aifw claude enable` o usa quando está no PATH | `uv tool install graphifyy` e `graphify install` |
| mattpocock/skills (demais) | `domain-modeling`, `codebase-design`, `improve-codebase-architecture`, `diagnosing-bugs`, `prototype`, `pr`, `retro`, `writing-for-agents`, `wizard`, `to-questionnaire`, `writing-fragments`, `writing-shape` | `npx skills add mattpocock/skills --skill <nome> -g -a claude-code -y` |
| wshobson/agents | `architecture-decision-records` e `openapi-spec-generation`, para ADRs e contratos | `npx skills add wshobson/agents --skill architecture-decision-records --skill openapi-spec-generation -g -a claude-code -y` |
| claude-code-setup | recomenda hooks, skills e MCPs para o projeto | `/plugin install claude-code-setup@claude-plugins-official` |
| Instruções universais | regras de comunicação, fatos e verificação | copie [AGENTS.md](AGENTS.md) para `~/.claude/CLAUDE.md` |

**Segurança** (threat model e revisão independente em L2/L3)

| Item | Para quê | Instalação |
| --- | --- | --- |
| Trail of Bits | `static-analysis`, `insecure-defaults`, `supply-chain-risk-auditor`, `differential-review`, `sharp-edges`, `property-based-testing` | `/plugin marketplace add trailofbits/skills` e `/plugin install <nome>@trailofbits` |
| security-audit (Cloudflare) | auditoria de segurança do projeto inteiro, só a pedido | `npx skills add cloudflare/security-audit-skill -g -a claude-code -y` |
| security-guidance | avisos de segurança durante edições e revisão do diff | `/plugin install security-guidance@claude-plugins-official` |

**Pesquisa e documentação**

| Item | Para quê | Instalação |
| --- | --- | --- |
| Context7 | documentação atual de bibliotecas (skill `find-docs`) | `npx skills add upstash/context7 --skill find-docs -g -a claude-code -y`; a skill chama `npx ctx7@latest`, sem instalar o CLI |
| Firecrawl | pesquisa e extração na web (`firecrawl-search`, `firecrawl-scrape`, `firecrawl-website-design-clone` e outras); exige chave da Firecrawl | `npx skills add firecrawl/skills -g -a claude-code -y` |
| find-skills | descobrir novas skills | `npx skills add vercel-labs/skills --skill find-skills -g -a claude-code -y` |
| caveman | respostas curtas quando pedido | `npx skills add juliusbrussee/caveman -g -a claude-code -y` |

**Web, mobile e design** (sem profile próprio; o `init` configura o gate `tests` pela stack)

| Item | Instalação |
| --- | --- |
| `impeccable` | `npx skills add pbakaus/impeccable -g -a claude-code -y` |
| `ui-ux-pro-max` | `npx skills add nextlevelbuilder/ui-ux-pro-max-skill -g -a claude-code -y` |
| `modern-web-guidance` | `npx skills add GoogleChrome/modern-web-guidance --skill modern-web-guidance -g -a claude-code -y` |
| `frontend-design` | `npx skills add anthropics/skills --skill frontend-design -g -a claude-code -y` |
| `web-design-guidelines`, `vercel-react-best-practices` | `npx skills add vercel-labs/agent-skills --skill web-design-guidelines --skill vercel-react-best-practices -g -a claude-code -y` |
| `shadcn` | `npx skills add shadcn-ui/ui -g -a claude-code -y` |
| `design-motion-principles` | `npx skills add kylezantos/design-motion-principles -g -a claude-code -y` |
| `playwright-cli` (testar telas) | `npm install -g @playwright/cli@latest` e `playwright-cli install --skills=claude --global` |
| Figma (plugin com MCP; exige autorização da conta) | diretório de plugins do Claude |

**Dados, documentos e produto**

| Item | Instalação |
| --- | --- |
| `supabase`, `supabase-postgres-best-practices` | `npx skills add supabase/agent-skills -g -a claude-code -y` |
| `docx`, `pdf`, `pptx`, `xlsx`, `skill-creator` | `npx skills add anthropics/skills --skill docx --skill pdf --skill pptx --skill xlsx --skill skill-creator -g -a claude-code -y` |
| `copywriting` | `npx skills add coreyhaines31/marketingskills --skill copywriting -g -a claude-code -y` |

### MCPs

| MCP | Para quê | Instalação |
| --- | --- | --- |
| markitdown | converter PDF, DOCX, XLSX e outros arquivos em Markdown | `claude mcp add markitdown -s user -- uvx markitdown-mcp` |
| Figma | arquivos de design e tokens | vem com o plugin Figma |

O navegador e o controle do computador já vêm no app desktop do Claude. As skills do Context7 e da Firecrawl usam os CLIs deles, sem MCP.

Já vêm com o Claude Code ou com o app desktop, sem instalação: `claude-api`, `dataviz`, `update-config`, `plugin-authoring`, `run`, as `anthropic-skills:*` do app (`anthropic-skills:docx`, `:pdf`, `:pptx`, `:xlsx`, `:google-workspace`; são as que o `skill-packs.yaml` cita, diferentes das `docx`, `pdf`, `pptx` e `xlsx` de `anthropics/skills` da tabela acima) e o MCP `claude-platform docs`.

O pacote `imagem nova` do `skill-packs.yaml` cita o MCP `nano-banana`, um servidor local do autor sem pacote público. Sem ele a sugestão não tem efeito: troque pelo seu gerador de imagens ou apague a linha.

### Serviços opcionais

| Serviço | Para quê | Configuração |
| --- | --- | --- |
| OpenRouter | avaliador de tarefas (`aifw change assess`), com o modelo `perplexity/pplx-decider-v1.3:free`; gratuito (endpoint `:free`) | crie uma chave de API comum (não de gerenciamento) e grave-a na variável de usuário `OPENROUTER_API_KEY`; inclua `openrouter` em `spec.externalAllowlist` e `assessment: {mode: "on"}` em `spec` no `aifw.yaml` |

## Primeiro uso em um projeto Flutter existente

Abra o PowerShell na raiz do projeto:

```powershell
Set-Location "C:\caminho\para\meu_app"
aifw init --id meu-app --name "Meu App" --existing
aifw claude enable
aifw doctor
aifw map check
aifw adopt analyze --json
aifw adopt analyze --write
aifw adopt apply
aifw intake status --json
```

O `aifw claude enable` liga os hooks no projeto. A aprovação é um "sim" no chat ao `aifw intake request-approval`, que o agente roda no fim da entrevista; `adopt approve` e `intake approve` ficam como reserva no terminal da pessoa.

Em seguida, peça ao Claude:

```text
Adote este projeto Flutter existente usando o AIFW. Faça discovery somente
 leitura, persista a proposta brownfield, aplique somente candidatos factuais e
 pare para revisão humana de responsabilidades, owners e relações. Depois
 conclua o intake, atualize o PROJECT_MAP e execute os gates
 proporcionais ao impacto. Não invente arquitetura a partir de nomes de pastas.
```

O `init` não reorganiza o código Flutter nem escolhe automaticamente Riverpod, Bloc, Clean Architecture ou outra arquitetura. Ele cria o plano de controle. O agente analisa o projeto e recomenda padrões pela análise do projeto, trade-offs e evidências.

## Primeiro uso em outros projetos

Depois de qualquer `init`, rode `aifw claude enable`; o intake é aprovado com um "sim" no chat (`intake request-approval`).

Projeto Web/React/JavaScript/TypeScript existente (sem flag de stack; o `init` configura o gate `tests` pelo script `test`):

```powershell
aifw init --id meu-site --name "Meu Site" --existing
aifw claude enable
```

Projeto Python existente:

```powershell
aifw init --id minha-api --name "Minha API" --python --existing
aifw claude enable
```

Projeto novo:

```powershell
aifw init --id novo-produto --name "Novo Produto"
aifw claude enable
```

Se a stack ainda não foi decidida, omita `--python`. O agente pesquisa e recomenda uma opção na entrevista do intake, antes da aprovação do mapa. Só existe o profile `python`; para outras stacks, omita a flag.

## Fluxo recomendado após o `init`

```text
1. doctor e map check
2. se existente: adopt analyze → apply → revisão
3. intake status
4. respostas humanas registradas no Charter e no mapa do projeto (docs/project-blueprint.md)
5. avaliações técnicas do agente, incluindo princípios e baseline brownfield
6. conferência do mapa pelo aifw-qa e um "sim" no chat (`intake request-approval`) para descoberta, Charter e mapa
7. decisão arquitetural quando necessária
8. map build
9. classificação L0-L3 da mudança
10. spec new → delta → tasks → trace para mudanças proporcionais ao risco
11. implementação, testes e quality gates
12. spec status ready, validate --change --write, spec archive, map check e documentação atualizada
```

Comandos típicos:

```powershell
aifw doctor
aifw map check
aifw adopt analyze --json
aifw adopt analyze --write
aifw adopt apply
aifw intake status --json
aifw template copy --name project-blueprint.md --output docs/project-blueprint.md
aifw intake request-approval
aifw map build
aifw change classify --behavior-change --local-only --reversible
aifw spec new add-feature --title "Add feature" --summary "Resultado esperado" --level L2
aifw validate --level L1
aifw map check
```

O campo `ready` do intake significa “o Charter está pronto”; a aprovação ainda exige o mapa do projeto preenchido e conferido pelo `aifw-qa` (`.aifw/intake-review.md`). O campo `complete` significa “decisões humanas e avaliações técnicas do agente estão concluídas”. O agente conduz a entrevista com a skill `grilling`, usando as perguntas de `intake status`. Você não precisa escolher manualmente SOLID ou Clean Code; o agente revisa o diff com a skill `code-review` contra os padrões documentados do repositório e apresenta findings concretos.

## Ajuda e saída JSON

Para descobrir a sintaxe atual:

```powershell
aifw --help
aifw init --help
```

A referência literal gerada de todos os comandos e opções está em [docs/cli-reference.generated.md](docs/cli-reference.generated.md).

Quase todos os comandos aceitam `--json`. Use essa opção para agentes, scripts e CI, porque a saída é estável e estruturada.

| Código | Significado |
| --- | --- |
| `0` | comando concluído ou verificação aprovada |
| `2` | comando válido, mas estado ainda incompleto, desatualizado ou bloqueado, inclusive os erros `BLOCKED`, `APPROVAL_REQUIRED` e `IMPASSE_OPEN` |
| `1` | erro de entrada, contrato, configuração ou execução |

Todo comando procura o `aifw.yaml` subindo a partir da pasta atual e age na raiz do projeto ([CLI](docs/cli.md#raiz-do-projeto)).

## Referência completa dos comandos

### `aifw init`

Inicializa o AIFW na pasta atual. Cria `aifw.yaml`, `.aifw/`, `PROJECT_MAP.md`, diretórios de documentação e contratos. Recusa sobrescrever um projeto já inicializado e criar um projeto dentro de outro.

```powershell
aifw init --id app --name "Projeto" --existing `
  --locale pt-BR --primary windows --targets windows,wsl,linux-ci
```

Opções principais:

- `--id`: identificador estável, curto e sem espaços;
- `--name`: nome humano do projeto;
- `--existing`: informa que já existe uma base de código;
- `--python`: profile primário (o único que existe);
- `--primary`: ambiente cotidiano (`windows`, `wsl` ou `linux`);
- `--targets`: ambientes que deverão ser validados;
- `--locale`: idioma dos artefatos do projeto.

### `aifw adopt analyze`

Analisa um projeto marcado `--existing`. Sem `--write`, é totalmente read-only; com `--write`, persiste um relatório factual e seu digest sem alterar catálogo, mapa ou aplicação.

```powershell
aifw adopt analyze --json
aifw adopt analyze --write
```

### `aifw adopt apply`, `status` e `approve`

`apply` acrescenta ao catálogo os candidatos factuais novos, sem reescrever entidade existente, escreve `docs/architecture/discovered.md` e recompila o mapa. Eles permanecem `confidence: candidate` até revisão humana. Antes da aprovação, `status` fica `stale` quando o repositório mudou depois da análise salva; depois dela continua `current` e só lista o que mudou ([detalhes](docs/existing-project-adoption.md)).

```powershell
aifw adopt apply
aifw adopt status
aifw adopt approve --by "human:proprietario"
```

No Claude Code, o "sim" ao `intake request-approval` já aprova a adoção; `adopt approve` é a reserva no seu terminal. `approve` confirma o digest revisado e não pode ser executado por uma identidade `agent:`. Edição posterior em candidato confirmado torna o status inválido; refaça `apply` + revisão. Refaça também a análise após mudanças estruturais importantes.

### `aifw spec`

Gerencia a verdade comportamental e o contexto completo de uma mudança:

```powershell
aifw spec new add-search --title "Adicionar busca" --summary "Busca autorizada" --level L2
aifw spec list
aifw spec show add-search
aifw spec validate add-search
aifw spec analyze add-search
aifw spec sync add-search --dry-run
aifw spec status add-search --set ready
aifw spec archive add-search
```

Edite os arquivos criados em `.aifw/changes/active/add-search/`. `validate` confere deltas contra `.aifw/specs/current/`; `analyze` confere a cadeia requisito–tarefa–cenário–teste/evidência; `sync` sempre é preview; `archive` revalida, atualiza current specs de forma atômica e guarda só o `change.yaml` da mudança em `archive/` (o contexto completo fica no git).

Use somente um delta por capability e títulos não vazios. Artefatos `passed` precisam apontar para arquivos existentes dentro do projeto; gates vinculados por `checkedBy` devem estar `passed`. A aprovação L3 e seu registro são conferidos novamente no archive. Se o resultado incluir `cleanupPending`, o commit foi preservado, mas restam arquivos de transação para limpeza após conferência; não repita o archive. Consulte [o lifecycle](docs/spec-lifecycle.md) para limites e recuperação.

Mudança L3 também exige:

```powershell
aifw spec approve change-core --by "human:proprietario" --record docs/adr/ADR-0042-core.md
```

### `aifw intake status`

Mostra perguntas humanas ainda ausentes, unknowns bloqueantes e avaliações pertencentes ao agente. As perguntas são a fronteira inicial da entrevista conduzida pela skill `grilling`.

```powershell
aifw intake status --json
```

Estados da avaliação técnica: `pending`, `current`, `stale` e `invalid`. Retorna código 2 enquanto `complete` for falso.

### `aifw intake request-approval`

Pede no chat a aprovação da descoberta (em projeto existente), do Charter e do mapa. Faltando algo (Charter incompleto, mapa sem preencher ou sem conferência atual, descoberta não aplicada), falha com `NOT_READY` e nada fica pendente. Depois dele a sessão fica congelada até a resposta: um "sim" aprova tudo, qualquer outra resposta cancela, e se um arquivo mudar antes dela nada é aprovado.

```powershell
aifw intake request-approval
```

### `aifw intake approve`

Reserva no terminal da pessoa para o `intake request-approval`.

Aprova o Project Charter e o mapa do projeto quando as decisões humanas estão prontas e `docs/project-blueprint.md` tem as sete seções preenchidas e `.aifw/intake-review.md` traz a conferência do conteúdo atual sem reprovação ([Project Intake](docs/project-intake.md)); sem isso falha com `NOT_READY` e diz o que falta. A identidade deve começar com `human:`. A aprovação não autoriza automaticamente deploy, gastos ou mudanças futuras.

```powershell
aifw intake approve --by "human:proprietario"
```

`--at` permite informar um timestamp ISO-8601; sem ele, a CLI usa o instante atual.

### `aifw map build`

Recompila `PROJECT_MAP.md` a partir de `.aifw/catalog.yaml`. Use após atualizar módulos, relações, contratos ou fontes de verdade.

```powershell
aifw map build
```

### `aifw map check`

Compara o mapa existente com o catálogo sem reescrevê-lo. Retorna código 2 se estiver desatualizado.

```powershell
aifw map check --json
```

### `aifw change classify`

Classifica impacto L0–L3 e informa artefatos, gates e rota cognitiva sugerida.

```powershell
aifw change classify --read-only
aifw change classify --docs-only --local-only --reversible
aifw change classify --behavior-change --local-only --reversible
aifw change classify --shared-contract --cross-module
aifw change classify --touches-auth --security-boundary
```

Sinais disponíveis:

- baixo impacto: `--read-only`, `--docs-only`, `--local-only`, `--reversible`;
- estrutural: `--behavior-change`, `--cross-module`, `--shared-contract`, `--global-design-system`;
- risco: `--sensitive-data`, `--external-cost`, `--production`, `--touches-auth`;
- crítico: `--framework-core`, `--constitution`, `--security-boundary`, `--destructive-migration`, `--breaking-contract`, `--irreversible-production`;
- complexidade independente do impacto: `--complexity fast|work|brain`.

### `aifw intake set`

Grava uma decisão no Charter, validando o schema. Editar um Charter aprovado o devolve a `draft`.

```powershell
aifw intake set --field problem --value "Reduzir o tempo de fechamento do caixa"
aifw intake set --field scope.out --value "[relatórios fiscais]"
aifw intake set --field documents --value "[{id: openapi, path: contracts/openapi.yaml}]"
```

`documents` é a lista dos documentos que o projeto precisa (`c4`, `openapi`, `asyncapi`, `design-tokens`, `storybook`, `runbook`, `observability`); `[]` quer dizer nenhum. Veja [Project Intake](docs/project-intake.md).

### `aifw change classify --diff`

Acrescenta aos sinais informados os derivados dos arquivos alterados no git (contratos do catálogo, mais de um componente, autenticação, deploy, governança, só documentação). Os sinais derivados só elevam o nível.

```powershell
aifw change classify --diff
aifw change classify --diff --base main --behavior-change
```

### `aifw secrets scan`

Procura segredos nos arquivos do projeto: chaves privadas, tokens da AWS, do GitHub e do Slack, chaves de API e senhas atribuídas em código, além de arquivos como `.env` versionados. Mostra arquivo, linha e tipo, nunca o valor. Uma linha com o comentário `aifw:allow-secret` é ignorada (use em fixtures de teste). É o gate `secret-scan`, obrigatório a partir de L1. Com `--history`, também lê as linhas adicionadas em todos os commits de todas as branches, porque um segredo apagado depois continua no histórico; cada achado traz o commit. Lê também os arquivos de `.aifw/changes/` (evidências incluídas), sem limite de tamanho. `--history` sem git é erro, não um resultado vazio.

```powershell
aifw secrets scan
aifw secrets scan --history
```

### `aifw template`

```powershell
aifw template list
aifw template copy --name threat-model.md --change minha-mudanca
aifw template copy --name runbook.md --output docs/runbooks/pagamentos.md
```

### `aifw change assess`

Avaliador de tarefas (veja [Roteamento](docs/routing.md)). Para funcionar, o `aifw.yaml` precisa de `spec.assessment.mode: "on"` (com aspas: leitores YAML 1.1 leem `on` sem aspas como verdadeiro; `shadow`, o nome antigo, continua valendo) e de `openrouter` em `spec.externalAllowlist`, e a chave de API do OpenRouter precisa estar na variável `OPENROUTER_API_KEY`. Cada pedido seu com 5 palavras ou mais é avaliado sozinho, em segundo plano; `change assess` serve para avaliar à mão ou com o piso de risco do diff. 
```powershell
aifw change assess --task "Adicionar validação de CEP no formulário" --diff
```

`spec.assessment.features` tem um só recurso, `tasks` (padrão). Os nomes antigos `impasse`, `intake`, `traceability`, `decisions` e `context` são aceitos e ignorados (ADR-0076).

### `aifw runs show`

Resume as sessões gravadas pelo hook em `.aifw/runs/`: edições, verificações, falhas e o que violou as regras do fluxo. Falhas repetidas sem impasse e respostas encerradas ignorando o aviso do Stop são achados e retornam código 2; código não verificado e edições em arquivos de controle aparecem em `notes`. `--session` com uma sessão que não existe é erro; `latest` sem registros devolve a lista vazia.

```powershell
aifw runs show --session latest
```

### `aifw claude check`

Mostra o que falta para o Claude Code operar o AIFW no projeto. `aifw doctor` inclui o mesmo resultado, sem alterar o código de saída.

### `aifw claude disable`

Desfaz o `aifw claude enable` no `.claude/` do projeto: hooks do AIFW, skill e subagentes intactos. Cópias que você editou ficam e são listadas; `aifw.yaml`, `.aifw/`, `.gitignore`, `.graphifyignore` e os git hooks do graphify não mudam. Só roda no seu terminal, com o id do projeto digitado por você. Detalhes em [Claude Code](docs/claude-code.md).

### `aifw hook explain`

Mostra o que o hook decide para uma chamada e por quê, sem executá-la nem gravar no log. Não avalia as regras de sessão (orquestração, delegação, pedido pendente).

```powershell
aifw hook explain --command "git push origin main"
aifw hook explain --tool Edit --file .aifw/runs/x.jsonl
```

### `aifw impasse`

Registra tentativas de correção e congela mudanças quando o limite é atingido. A evidência de `attempt` e `revalidate` precisa ser um arquivo do projeto que exista. Consulte [Prevenção de impasse](docs/impasse-prevention.md).

```powershell
aifw impasse open --id login-radius --impact L2
aifw impasse attempt --id login-radius --hypothesis "..." --intervention "..." --evidence logs/run1.txt --outcome failure
aifw impasse status --json
```

`decide` exige identidade `human:` e um registro existente no projeto; com `--reject`, grava a rejeição e o caso volta a `OPEN`, congelado. `close --id <id> --reason "..." --by human:<nome>` encerra um caso não resolvido sem revalidação e descongela as edições. Os dois só rodam no seu próprio terminal e pedem que você digite o id do projeto.

### `aifw doctor`

Verifica Python e Git do ambiente atual e a integração com o Claude Code. Não consulta o WSL (ADR-0076): no WSL, rode o `aifw doctor` instalado lá.

```powershell
aifw doctor --json
```

### `aifw validate`

Executa os quality gates selecionados para o nível de impacto.

```powershell
aifw validate --level L0
aifw validate --level L1
aifw validate --level L2
aifw validate --level L3
aifw validate --change <id> --write
```

Com `--change`, o nível e a aprovação vêm da spec change. Além dos gates, o comando confere os artefatos exigidos pelo nível (L2: plano técnico, rollback e revisão independente; L3: também RFC, threat model, migração e ADR) e, com `--write`, grava `evidence/validation.json` com o digest da mudança e do código. `aifw spec archive` exige essa validação sem bloqueios e atual.

- L0: verificações mecânicas proporcionais;
- L1: mudança local e reversível;
- L2: feature, módulo ou contrato compartilhado;
- L3: arquitetura, autenticação, segurança, framework ou mudança crítica.

Gate obrigatório ausente ou sem evidência bloqueia; não vira aprovação implícita.

## O que você precisa decidir e o que o agente decide

Você decide:

- problema, público e resultado esperado;
- o que entra e o que fica fora;
- restrições, dados, riscos e custos;
- autonomia para Git, serviços, preview e produção;
- quais documentos o projeto precisa;
- preferências ou proibições técnicas que realmente existam;
- aprovação de Charter, ADRs e mudanças críticas.

O agente descobre ou recomenda:

- stack quando não foi determinada;
- arquitetura e padrões adequados ao contexto;
- quais princípios são aplicáveis;
- nível L0–L3 e complexidade da tarefa;
- testes, gates, documentação e evidências necessárias.

## Arquivos que você consultará com mais frequência

| Arquivo | Função |
| --- | --- |
| `PROJECT_MAP.md` | entrada rápida para humano ou IA |
| `.aifw/charter.yaml` | decisões do início do projeto |
| `aifw.yaml` | versão, ambientes e profiles |
| `.aifw/catalog.yaml` | fatos que geram o mapa |
| `.aifw/gates.yaml` | quality gates |
| `.aifw/permissions.yaml` | autonomia e efeitos colaterais |
| `docs/adr/` | decisões arquiteturais persistidas |

## Manutenção deste guia

`python scripts/generate_cli_reference.py` gera a referência diretamente do parser; use Python 3.13 ou mais novo, porque versões anteriores quebram as linhas de uso de outra forma. O mesmo comando com `--check` detecta divergências. Execute dentro do ambiente instalado, por exemplo com `uv run --no-sync python`.

```powershell
uv run --no-sync ruff check python tests_python scripts setup.py
uv run --no-sync python -m pytest -q -n auto
uv run --no-sync python -m build --no-isolation
uv run --no-sync aifw map check
```
