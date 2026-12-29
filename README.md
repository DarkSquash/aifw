# AIFW — AI Software Engineering Framework

O AIFW é um plano de controle versionado para desenvolvimento de software com agentes. Ele transforma decisões, limites de autonomia, contratos, evidências e qualidade em arquivos e regras executáveis dentro do repositório.

O núcleo é independente do agente. O host de referência é o Claude Code, integrado por skill; outro executor pode entrar da mesma forma, e nenhum fornecedor define a Constitution, o lifecycle L0–L3 ou as fontes de verdade do projeto.

> Estado: `v0.5.0`, control plane funcional. O agente trabalha com autonomia dentro de uma mudança aprovada no chat e o hook libera ou nega em vez de parar para perguntar ([ADR-0037](docs/decisions/ADR-0037-agent-autonomy.md), [ADR-0108](docs/decisions/ADR-0108-hook-allows-or-denies.md)).

## Quando o agente pede sua aprovação

| Pede sua aprovação | O hook nega | Roda sem perguntar |
| --- | --- | --- |
| plano de uma mudança L2/L3, uma vez, respondido no chat ("sim") | push para a branch padrão, de tags ou de várias branches, force push sem `--force-with-lease`, apagar branch remota, merge de PR, comando do `gh` desconhecido ou que muda segredo ou configuração | commits, push para branch de trabalho, `--force-with-lease` nela, PR e comentário em PR (com `externalServices.writes: denied`, PR e comentário são negados) |
| impasse, decisões de arquitetura, e Charter, mapa e adoção (um "sim" no chat para os três) | excluir a pasta raiz do projeto, uma que a contenha ou `.aifw` e `.claude` inteiras; `DROP TABLE`, `TRUNCATE`, `dd`, `format`, `mkfs`, `shred`; apagar em banco de dados remoto; apagar release | excluir outros arquivos (os do AIFW também), editar arquivos de controle, `DELETE` em banco desta máquina, citar SQL numa busca ou num texto (`grep`, `git`, `gh`) |
| o que você configurou para perguntar (`installs: ask`, `commits: ask`, `mcpServers.ask`, `protectedPaths`, `human-approval`) e erro do próprio hook | deploy de produção (`productionDeployment: denied`, padrão de projeto novo), sessão na nuvem | escrever em serviço externo (na allowlist ou não), publicar pacote, imagem, release ou gist (os dois seguem `externalServices.writes`: `human-approval` pede, `denied` nega), deploy de preview, instalar e `git clone`, subagentes, leituras externas |
| | arquivo de segredo citado na mesma chamada que publica ou escreve fora da máquina, ou entregue a um CLI de hospedagem | comando que só cita um arquivo de segredo, escrita em localhost, código opaco (`python -c`, scripts) |

A negação diz ao agente como seguir; o que é seu (merge, deploy, exclusão em banco) ele entrega como comando no fim.

Ler segredos (`.env`, chaves, credenciais na pasta do usuário, `printenv`, `echo` de um token) é sempre negado. Conectores MCP não seguem `externalServices.writes`; o controle deles é `mcpServers.deny` e `mcpServers.ask`.

## O que já funciona

- Project Intake adaptativo e Project Charter aprovado por humano;
- manifesto com versão do framework fixada por projeto;
- hierarquia de autoridade documentada: Constitution/core, preferências pessoais, capability profiles, stack profiles e regras do projeto;
- classificação de impacto L0–L3 separada da complexidade da tarefa;
- `PROJECT_MAP.md` compilado a partir de catálogo e fontes de verdade;
- inventário de documentação e checagem de referências;
- blocos de instruções comuns para agentes, preservando o AGENTS universal;
- ciclo executável de capability specs, deltas, tarefas, evidências e archive atômico;
- analisador de rastreabilidade requisito → cenário → tarefa → teste/gate;
- adoção brownfield em duas fases, com discovery factual, candidatos revisáveis e confirmação humana;
- quality gates progressivos, distinguindo hard gate, auditoria e aprovação humana;
- máquina de estados para prevenção de impasse e loops de correção;
- política de permissões para Git local/remoto (branches de trabalho livres, branch padrão protegida), deploy, serviços externos com allowlist, publicação e delegação;
- integração com o Claude Code ativada por projeto (`/aifw new|adopt`), com skill de fluxo e tabela de modelos por complexidade (L1–L3) e nível (FAST/SAFE/CRITICAL) sempre ligada, e subagentes por papel com modelo e esforço fixos: o agente principal orquestra e planeja, o rápido (Haiku, em L1 FAST e SAFE) e o executor (Sonnet, no resto) trabalham, e a revisão tem o QA e, em L2 CRITICAL, L3 SAFE e L3 CRITICAL, antes dele o adversário, com o security e o tester por gatilho (código sensível e UI no diff), mais o explorador (sete papéis; ADR-0048, ADR-0069);
- hooks que aplicam permissões, impasses e arquivos de controle a cada ação, leem os comandos de shell como um shell (inclusive scripts e `package.json` que o comando executa), gravam a aprovação do plano a partir da sua resposta no chat e impedem concluir com código não verificado;
- avaliador de tarefas que classifica cada pedido (risco, importância, complexidade) e entrega ao agente o caminho (complexidade L1, L2 ou L3 e nível FAST, SAFE ou CRITICAL), com piso de risco vindo do diff;
- validação por mudança (`validate --change`) exigida pelo archive, secret scan e resumo das sessões (`runs show`);
- testes de conformidade comportamental do agente;
- seleção direta de stack no `init` por `--python`, validada antes de qualquer arquivo ser criado;
- diagnóstico de Python, Git e da integração com o Claude Code;
- schemas JSON 2020-12, templates de specs/ADRs/C4/OpenAPI/AsyncAPI, segurança, observabilidade e runbooks;
- CI em Windows e Linux.

## Fluxo de um projeto

```text
DISCOVERY (somente leitura) → BASELINE BROWNFIELD, se existente
        ↓
PROJECT INTAKE → PROJECT CHARTER → aprovação humana
        ↓
RESEARCH → SPEC CHANGE + DELTAS → TECHNICAL PLAN
        ↓
CHANGE CASE L0–L3 → plano aprovado no chat (L2/L3)
        ↓
IMPLEMENTAÇÃO → TRACE → TESTES → AUDITORIAS → QUALITY GATES
        ↓
ARCHIVE ATÔMICO → CURRENT SPECS + PROJECT_MAP + ADRs + docs
```

O agente pode descobrir tecnologia e recomendar a stack. O usuário não precisa saber escolher React, Python, banco de dados ou hosting no primeiro contato. O que precisa vir do humano é intenção, limites, risco e autoridade; consulte [Project Intake](docs/project-intake.md).

## Início rápido

Para aproveitar documentação existente, consulte
[Inventário de documentação e consistência das instruções](docs/context-intelligence.md).

Requisitos: Python 3.11 ou superior.

Para usar em qualquer projeto com o Claude Code, na pasta do AIFW, com uv instalado:

```powershell
uv tool install .
aifw claude install
```

Depois, na pasta de um projeto, abra o Claude Code e digite `/aifw new` (do zero) ou `/aifw adopt` (projeto existente). O AIFW fica desligado nos demais projetos; só o hook das [skills obrigatórias](HOW_TO_USE.md#skills-obrigatórias) vale em todos. Detalhes em [Claude Code](docs/claude-code.md). Skills, plugins e MCPs obrigatórios e recomendados: [HOW_TO_USE](HOW_TO_USE.md#skills-plugins-e-mcps).

Para inicializar um projeto:

```powershell
aifw init `
  --id meu-projeto `
  --name "Meu Projeto" `
  --existing `
  --primary windows `
  --targets windows,wsl,linux-ci
aifw claude enable
```

No caminho manual, o `aifw claude enable` liga os hooks no projeto, e a aprovação é um "sim" no chat ao `aifw intake request-approval` (`adopt approve` e `intake approve`, no terminal da pessoa, ficam como reserva).

Depois:

```powershell
aifw intake status
aifw adopt analyze --write
aifw adopt apply
aifw map check
aifw change classify --behavior-change --local-only --reversible
aifw validate --level L1
aifw doctor
```

A CLI não é uma interface que o usuário final precisa operar diariamente. Ela é o **plano de controle** usado pelo agente, pela CI e por automações para produzir resultados determinísticos. Humanos definem intenção e limites, respondem ao plano e aprovam decisões; o agente executa os comandos por trás do fluxo.

No status do intake, `ready` significa que o Charter está pronto e `complete` significa que o intake inteiro está concluído; a aprovação exige também o mapa do projeto, docs/project-blueprint.md, que guarda o que foi decidido (o `PROJECT_MAP.md` é gerado e mostra o que existe), conferido antes pelo `aifw-qa`. Em projetos existentes, o baseline `brownfield-mapping` aparece em `agentAssessments`; o agente produz as evidências e o humano confirma apenas o que exige julgamento. A entrevista do intake usa a skill `grilling` e a revisão do diff usa a skill `code-review` contra os padrões documentados do repositório ([ADR-0013](docs/decisions/ADR-0013-skill-delegation.md)).

## Desenvolver o próprio AIFW

Com uv instalado, na pasta do AIFW, prepare o ambiente local:

```powershell
uv sync --locked --extra dev
uv run --no-sync python -m pytest -q -n auto
uv run --no-sync aifw --version
```

## Estrutura

```text
python/aifw/       regras independentes de fornecedor
schemas/           contratos JSON Schema 2020-12
policies/          invariantes do framework
profiles/          capacidades e stacks opcionais
templates/         scaffold, ADR, deltas e tarefas, threat model, C4, contratos, design e operações
docs/              arquitetura, políticas e decisões
tests_python/      testes unitários e workflows ponta a ponta
```

Em um projeto inicializado:

```text
aifw.yaml                       versão, ambiente, perfis e allowlist
.aifw/charter.yaml              decisões humanas e aprovação
.aifw/catalog.yaml              fonte do PROJECT_MAP
.aifw/gates.yaml                quality gates progressivos
.aifw/permissions.yaml          limites de efeitos colaterais
.aifw/specs/current/             comportamento atualmente aceito
.aifw/changes/active/            propostas, deltas, tarefas e evidências
.aifw/changes/archive/           só o change.yaml das mudanças concluídas (o contexto completo fica no git)
.aifw/adoption/                  discovery e aprovação brownfield
.aifw/decisions/                registros de decisão já aprovados (legado, protegidos pelo hook)
.aifw/project-rules.yaml        exceções/regras específicas, opcional
PROJECT_MAP.md                  entrada compilada para humano ou IA
docs/adr/                       decisões arquiteturais
docs/runbooks/                  operação e recuperação
contracts/                      OpenAPI, AsyncAPI e demais contratos
```

## Python, Flutter, Web e WSL

O núcleo e a CLI usam Python. Os projetos governados podem usar outras stacks, mas só existe o profile `python` (`profiles/`); para as demais, o `init` preenche o gate `tests` pela stack e o resto é configurado em `.aifw/gates.yaml`. Os contratos persistidos continuam em YAML/JSON/Markdown.

O histórico TypeScript foi separado da implementação ativa. Consulte [ADR-0011](docs/decisions/ADR-0011-python-runtime.md) e [Windows e WSL](docs/windows-wsl.md).

## Princípios essenciais

1. Uma conversa com IA nunca é fonte de verdade arquitetural.
2. Descoberta precede recomendação; spec precede implementação quando o risco exige.
3. Impacto L0–L3 e complexidade da tarefa são eixos diferentes.
4. Toda permissão delegada a um subagente é limitada pelo teto do agente pai.
5. Um gate obrigatório ausente é bloqueio, não aprovação implícita.
6. Não há exceção temporária: gate que não passa se corrige, ou muda por confirmação humana ou ADR.
7. Um possível defeito do framework abre impasse; não autoriza o agente a mudar o framework sozinho.
8. Autonomia no que fica registrado e é reversível; decisão humana no que sai do projeto ou não volta atrás.

## Documentação principal

- [Como usar o AIFW](HOW_TO_USE.md)
- [Integração com Claude Code: instruções e skill](docs/claude-code.md)
- [Constitution](CONSTITUTION.md)
- [Arquitetura](docs/architecture.md)
- [Hierarquia de autoridade](docs/authority.md)
- [Project Intake](docs/project-intake.md)
- [Lifecycle L0–L3](docs/change-lifecycle.md)
- [Prevenção de impasse](docs/impasse-prevention.md)
- [PROJECT_MAP](docs/project-map.md)
- [Quality gates](docs/quality-gates.md)
- [Conformidade do agente](docs/agent-conformance.md)
- [Roteamento por complexidade e risco](docs/routing.md)
- [MCPs, skills e extensões](docs/tooling-and-mcps.md)
- [CLI](docs/cli.md)
- [Adoção de projeto existente](docs/existing-project-adoption.md)
- [Ciclo executável de specs](docs/spec-lifecycle.md)
- [Rastreabilidade](docs/traceability.md)

## Limites deliberados

- O mapeamento brownfield automatiza fatos, não compreensão semântica incerta: responsabilidades, owners, boundaries e fluxos de negócio ainda exigem evidência e revisão.
- O framework não escolhe provedores de produção.
- O hook protege contra erros do agente e caminhos óbvios; não é um sandbox contra um agente determinado a contorná-lo. A contenção de verdade é o sandbox do sistema operacional do Claude Code ([ADR-0034](docs/decisions/ADR-0034-hook-indirect-code.md)).

## Licença

MIT. Consulte [LICENSE](LICENSE).
