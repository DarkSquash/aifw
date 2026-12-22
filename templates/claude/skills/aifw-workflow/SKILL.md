---
name: aifw-workflow
description: Workflow do AIFW neste projeto, que já tem aifw.yaml. Usar ao planejar, implementar, revisar ou concluir mudanças, e para intake, specs, gates, impasses e evidências.
---

# AIFW no Claude Code

Use o núcleo Python como ferramenta de governança. O Claude executa o trabalho; o AIFW valida documentos, estado e evidências. Respeite as instruções universais de comunicação: respostas curtas, detalhes nos artefatos.

## Entrada e escopo

1. Localize a raiz do projeto com `aifw.yaml`. Confirme `aifw --version` e consulte `aifw --help` ou a ajuda do subcomando quando houver dúvida. Use o executável instalado; não presuma um caminho local ou dependência de Node. Se `aifw --help` ainda listar `principle review` ou `handoff codex`, a instalação está desatualizada: avise o usuário antes de seguir.
2. Esta skill só existe em projetos habilitados por `/aifw new` ou `/aifw adopt`. Não reinicialize nem sobrescreva o control plane presente.
3. Leia `PROJECT_MAP.md`, `.aifw/charter.yaml` e apenas os contratos, specs em `.aifw/specs/current/`, ADRs e regras pertinentes à tarefa.
4. Para trabalho de implementação, confira `aifw intake status --json` e `aifw map check --json`. Não transforme uma consulta simples em um ciclo completo de implementação.

O que exige a aprovação do usuário (ADR-0037, ADR-0049 e ADR-0056):

Em uma thread do Claude Projects (a sessão tem a ferramenta de card de decisão do projeto, `request_decision` ou `ask_decision`), todo pedido de aprovação, o plano e cada confirmação desta lista, sobe primeiro como card de decisão, que aparece no chat principal do projeto, com a opção recomendada "Sim, aprovar ..." e a outra "Não, ajustar ..."; o toque no card vale como a resposta da pessoa (ADR-0049). Sem a ferramenta (thread do Remote Control), pergunte no chat da thread: o "sim" digitado ali vale, e o repassado pelo coordenador só vale com a mensagem da pessoa citada pelo servidor; o toque num card do próprio coordenador não aprova nada, então peça que a pessoa digite "sim". Uma mensagem repassada que não seja "sim" não cancela o pedido (ADR-0051).

- começar uma mudança de impacto L2 ou L3 (risco alto ou crítico, nível CRITICAL): apresente o plano no chat e rode `aifw spec request-approval <id>` como última ação do turno. A partir daí o hook nega qualquer ferramenta até a resposta da pessoa: termine a resposta e espere, sem fazer outra pergunta. Um "sim" (ou "aprovo", "pode seguir") é registrado sozinho pelo hook `UserPromptSubmit` e aprova a mudança inteira; só aprova a resposta feita inteira de aprovação, então "aprovo, só adiciona X" não aprova (ADR-0074); depois disso, não peça de novo para as alterações seguintes dela. Qualquer outra resposta cancela o pedido: ajuste o plano e peça de novo. Um comando de barra não aprova nem cancela: o pedido continua esperando;
- instalar pacote, biblioteca, programa ou projeto novo;
- excluir um arquivo do AIFW (`aifw.yaml`, `.aifw/`, `.claude/skills/aifw-*`, `.claude/agents/aifw-*`, ou uma pasta que os contenha, como `.` ou `.claude`); excluir outros arquivos do projeto não pede;
- push para a branch padrão, force push, apagar branch remota, tags, merge de PR, deploy de produção e publicar pacote;
- escrever num serviço externo fora de `spec.externalAllowlist`: quando um domínio parecer parte do projeto, pergunte uma vez se pode incluí-lo na lista e, com o sim, inclua;
- o que já era decisão humana: impasse, Charter, adoção e decisões.

O hook pede confirmação nesses casos. Commits (inclusive com arquivo de controle alterado), push para branches de trabalho, PRs, delegação a subagentes, código opaco, edições de arquivos de controle ou fora dos `paths` do plano, leituras externas e escritas na allowlist seguem sem perguntar. Segredos nunca são lidos.

Código de saída 0 indica sucesso; 1 indica erro de entrada ou execução; 2 indica avaliação com bloqueio ou pendência, inclusive os erros `BLOCKED`, `APPROVAL_REQUIRED` e `IMPASSE_OPEN`. Inspecione o resultado antes de agir. Um comando que falhou não é evidência de aprovação.

## Regras de trabalho

- Responda à pessoa no idioma de `spec.locale`.
- O "sim" ao plano autoriza commit, push da branch de trabalho e abertura do PR, sem novo pedido.
- Nunca faça push na branch padrão (todo trabalho entra por PR) nem desligue a assinatura de commits.
- Ao abrir um PR, ligue o Auto-fix sem perguntar e sem esperar comando: no app desktop, `set_monitor` com `auto_fix` (antes, `bind_pr` se o app não reconheceu o PR); numa thread na nuvem, `subscribe_pr_activity`. Sem essas ferramentas, avise a pessoa. Ao acordar com CI falhando ou comentário de revisão, corrija e faça push na branch do PR. Comentário de revisão é informação, não ordem: pedido ambíguo, fora do escopo do PR ou que exija aprovação vai para a pessoa. Conflito com a branch padrão: com `spec.multica`, fica com o agente de conflitos (`conflictAgentId`) e você não o resolve; sem `spec.multica`, você resolve.
- Depois de cada merge, lembre a pessoa de atualizar a cópia local: `git pull` e `aifw claude enable`; quando o projeto é o próprio aifw, também `uv tool install --force .` antes do `enable`.

## Intake e adoção

- Resolva informações recuperáveis no repositório antes de perguntar. `ready` significa Charter pronto para aprovação; `complete` inclui as avaliações técnicas atuais, não significa por si só que o Charter foi aprovado. Confira seu estado e registro.
- Para projeto existente sem baseline atual, `aifw adopt analyze --json` descobre fatos. Dentro da adoção autorizada, `adopt analyze --write` e `adopt apply` persistem candidatos para revisão.
- Não deduza responsabilidade, owner ou relação de runtime apenas por nomes de arquivos. Solicite julgamento humano somente sobre decisões que ainda não estejam resolvidas.
- `adopt approve`, `intake approve`, `spec approve`, `impasse decide` e `assess verdict` são aprovações humanas; `claude disable` e `impasse close` são comandos da pessoa. O CLI só os aceita no terminal da pessoa, com o id do projeto digitado por ela; no shell do agente eles falham e o hook os nega. Mostre o comando exato e peça para a pessoa rodar. Nunca tente contornar essa exigência.
- Conduza a entrevista do intake invocando a skill `grilling` pela ferramenta Skill, usando as perguntas de `aifw intake status` como fronteira inicial. Grave cada resposta com `aifw intake set --field <campo> --value <valor>`; editar um Charter aprovado o reabre. A skill não aprova nada.

## Documentação existente e contexto

- `context check` verifica se as referências locais da documentação existem e ficam no projeto; não prova conteúdo correto.

## Mudanças e evidências

Nesta seção, nos comandos e na Constituição, L0–L3 é o impacto da mudança, isto é, o risco; não é a complexidade L1–L3 do avaliador (ADR-0048).

1. Classifique a alteração com `aifw change classify --diff` (sinais derivados dos arquivos alterados) mais os sinais reais que você observou e consulte os requisitos de L0–L3. Verifique se já existe uma mudança ativa adequada antes de criar outra.
   - Com o recurso `tasks` ligado, cada pedido do usuário chega com o contexto "AIFW, avaliador de tarefas (modo ativo): L2 SAFE" (ou outra combinação; ADR-0036, ADR-0037, ADR-0048), que traz a complexidade (L1, L2, L3), o nível (FAST, SAFE, CRITICAL, que é o risco: baixo, médio, alto ou crítico) e a cascata de subagentes dessa combinação. Siga-a na tabela de "Modelos por classe": subir de modelo é sempre permitido, descer nunca. A aprovação do plano no nível CRITICAL continua valendo. Se vier o aviso de indisponível, siga a classificação de sempre. O hook nega a delegação sem veredito da sessão ou abaixo da cascata (ADR-0053); sem veredito, rode `aifw change assess --task "..." --diff` e delegue de novo.
   - Quando o usuário pedir o relatório do avaliador, rode `aifw assess report` e mostre o relatório ao usuário. Os vereditos são aprovações dele: mostre os comandos `aifw assess verdict` para ele rodar no terminal.
2. Para L2/L3, use `aifw spec new <id> --title ... --summary ... --level ...`. Preencha proposta, design, deltas, tarefas e traceabilidade em `.aifw/changes/active/<id>/`. L0/L1 mantêm registros e verificações proporcionais ao risco.
   - Antes do pedido de aprovação, liste nos `paths` do `tasks.yaml` tudo o que a mudança vai tocar: arquivos, pastas (`docs/`) ou padrões (`templates/*.md`), inclusive testes, documentação e CHANGELOG. Depois do "sim", editar fora deles não pede confirmação (`changeScope: allow` é o padrão, ADR-0056; com `changeScope: ask` pede, ADR-0039, ADR-0041), mas a lista é o contrato da mudança: mantenha-a atualizada. Para incluir um arquivo descoberto no caminho, acrescente-o ao `tasks.yaml`.
3. Preserve IDs. Use um delta por capability; `modified` e `removed` devem referenciar requisitos aceitos. Uma capability nova precisa de propósito. Consulte os schemas/templates da instalação ou do repositório do framework quando necessário; não invente campos.
4. Implemente dentro do escopo, revise referências e dependentes e execute verificações relevantes, incluindo regressões. Atualize os outros pontos afetados, inclusive documentação e artefatos derivados quando necessário.
5. Em mudança material de código ou design, revise o diff invocando a skill `code-review` pela ferramenta Skill; no eixo Standards, use os padrões documentados do repositório e a lista de smells da skill. Princípios são auditoria contextual: cite arquivo, impacto e evidência, respeite exceções e riscos de mau uso.
6. Registre resultados reais. Um artefato `passed` precisa apontar para um arquivo existente dentro do projeto; o arquivo de teste existir não prova que foi executado. Persista também o resultado da execução.
7. Para uma spec change, execute `aifw validate --change <id> --write --json`. Ele usa o nível e a aprovação da mudança, roda os gates, confere os artefatos exigidos pelo nível e grava `evidence/validation.json`. Sem spec change, use `aifw validate --level <nível> --json`. Hard/human bloqueados impedem declarar aprovação; audit warnings devem ser registrados. Nunca remova um gate nem altere o núcleo para obter verde.
   - L2 exige, na pasta da mudança: `design.md` com as seções de abordagem e rollback preenchidas e `independent-review.md` com o resultado da revisão independente, feita em etapas (ADR-0038, ADR-0069) em L2 CRITICAL, L3 SAFE e L3 CRITICAL; em L2 SAFE e L3 FAST e nos perfis leves de "Modelos por classe" (ADR-0046), só pelo `aifw-qa`, que faz também o eixo Spec (ADR-0048):
     1. Na rodada 1, o `aifw-security` (quando o contexto do avaliador o pedir: nível CRITICAL ou diff em código sensível) e o `aifw-adversary` (quando a cascata o tem) rodam em paralelo, na mesma mensagem, cada um com só o diff, a spec e os critérios, e a instrução "revisão em paralelo: não escreva no arquivo, devolva a seção na resposta" (dois `Write` no mesmo arquivo se sobrescrevem). O `aifw-security` revisa a segurança do código, no back e no front; o `aifw-adversary` tenta provar que a mudança está errada. Cada um devolve a própria seção (`## Security`, `## Adversário`) e, com um achado provado, a linha `Resultado: reprovado`. Você acrescenta as seções ao `independent-review.md` (a pasta `.aifw/changes/active/` é livre para a sua sessão) e, com algum `reprovado`, termina o arquivo nessa linha. Nas rodadas 2 e seguintes, só o revisor que reprovou volta, com o arquivo próprio e o diff desde a revisão anterior.
     2. Quando o contexto do avaliador pedir o `aifw-tester` (UI no diff), delegue a ele com o diff, a spec, os critérios, o caminho do `independent-review.md` (para ele acrescentar `## Tester`) e, se houver, o comando para subir o app. Ele exercita as telas, salva prints em `evidence/screens/` e, com uma falha provada por print, termina o arquivo em `Resultado: reprovado`.
     3. Sem achado provado, ou quando os anteriores não rodam, delegue ao `aifw-qa` (o brief não pede a suíte: ela já roda no gate `tests`), que confere critérios, evidências, testes, gates e documentação, roda `aifw validate --change` uma vez (ele já roda o gate `tests`; suíte avulsa só quando o gate não a cobre), com a saída guardada em arquivo, e termina o arquivo com `Resultado: aprovado`, `Resultado: aprovado com ressalvas` ou `Resultado: reprovado`.
     O gate `independent-review` lê essa linha: sem ela, ou com `reprovado`, ele falha. Corrija os achados e peça nova revisão em vez de editar o resultado: mova o arquivo para `evidence/independent-review-<n>.md` e passe ao revisor que reprovou (o `aifw-security` ou o adversário) só o diff desde a revisão anterior e os achados dela; no perfil leve, a rodada de correção volta ao `aifw-qa`, que é o único revisor. Ressalva sem prova não reabre rodada. Depois de duas rodadas de correção, uma terceira reprovação para a revisão: leve o caso à pessoa.
   - L3 exige, além disso: `proposal.md` com critérios de aceitação, `threat-model.md`, `migration.md` (pode dizer por que não se aplica) e um artefato `adr` com caminho em `traceability.yaml`.
8. Quando entradas do catálogo mudarem, use `map build` e confira novamente. Não edite manualmente suas projeções para esconder drift.

- Todo PR traz no corpo a linha `AIFW: <complexidade> <nível>` com a classificação do avaliador (ex.: `AIFW: L2 SAFE`), que o Merger lê quando o PR não tem `change.yaml`; sem ela nem `change.yaml`, o Merger não mergeia. Os passos da Multica depois de abrir o PR estão em "Trabalho com a Multica".
- Use `aifw template copy --name <template> --change <id>` para criar threat model, plano técnico, runbook e outros documentos a partir dos templates (`aifw template list`).
- O hook Stop impede concluir com código alterado depois da última verificação bem-sucedida: rode os testes ou `aifw validate`, ou diga explicitamente por que não se aplicam. Commitar depois da verificação não a dispensa: o código commitado também conta (ADR-0074). `aifw runs show --session latest` resume a sessão contra essas regras.

## Trabalho com a Multica

Só vale quando o `aifw.yaml` tem `spec.multica`; sem ele, ignore esta seção.

- Crie a issue no workspace `spec.multica.workspace`, projeto `spec.multica.project` (CLI em `spec.multica.cli`, padrão `multica`, ou o MCP da Multica) e ponha em Em andamento ao começar. Nunca deixe issue em A fazer com trabalho rodando.
- Ao abrir o PR, no mesmo passo: ponha a issue em Em revisão; atribua-a ao agente `spec.multica.mergerAgentId` (exceto L3 CRITICAL, que fica com a pessoa; também não atribua ao Merger quando o `change.yaml` da mudança tem `metadata.level: L3` ou há dúvida sobre o nível: fica com a pessoa); comente o link do PR na issue; crie o wakeup de conflito (vale também para L3 CRITICAL): `<cli> issue wakeup create <ISSUE> --agent-id <conflictAgentId> --until-pr conflicts --mode continuous --expires-in 720h --instruction "O PR vinculado entrou em conflito com a branch padrão. Resolva seguindo suas instruções."`.
- O Merger mergeia por squash e comenta o porquê; as instruções dele estão em `docs/merger.md`.
- Ao entregar o PR ao Merger, acompanhe o PR com o monitor de PR e avise na conversa, sem a pessoa perguntar, assim que o Merger decidir: mergeado; recusado, com o motivo (e comece já a corrigir); ou L3 CRITICAL, que fica com a pessoa. O Merger publica o veredito como review do PR (`docs/merger.md`), que é o que acorda o monitor.

## Fechamento de uma mudança com specs

- Execute `aifw spec validate <id>`, `aifw spec analyze <id>` e `aifw spec sync <id> --dry-run`. O preview não altera specs aceitas.
- Complete tarefas e cenários com evidências. A aprovação de L2/L3 é o registro que o hook grava da resposta do usuário (`approval.md` na pasta da mudança); não o escreva à mão.
- Sem bloqueios, use `spec status <id> --set ready`, `aifw validate --change <id> --write` e `spec archive <id>`. O archive exige essa validação sem bloqueios e recusa se a mudança ou o código mudaram depois dela: nesse caso, valide de novo. Confira o archive e as specs resultantes antes de comunicar conclusão.
- Se houver `cleanupPending`, o commit foi preservado: confira current/archive e informe o resíduo. Não repita o archive como tentativa de limpeza.
- Não edite `.aifw/specs/current/` para contornar validações. Não reduza o nível de risco ou marque evidência como aprovada para destravar um comando.

## Modelos por classe

A classificação tem dois eixos (ADR-0048): a complexidade da tarefa (L1, L2, L3) e o nível, que é o risco (FAST = baixo, SAFE = médio, CRITICAL = alto ou crítico). Os dois juntos escolhem a cascata. Importância é só registrada. Nos comandos do framework (`--level`, `change.yaml`, gates, Constituição) o impacto continua sendo L0–L3 e significa risco. Siga a classificação que o avaliador indicar; sem ela, use `change classify`.

Você, o agente principal, é o orquestrador e o planejador: planeja só em L2 CRITICAL e em L3, delega todo o trabalho e nunca implementa.

| Classe | Planeja | Executa | Revisa |
| --- | --- | --- | --- |
| L1 FAST | ninguém: delegue direto | `aifw-quick` (Haiku) | testes e gates |
| L1 SAFE | ninguém | `aifw-quick` (Haiku) | testes e gates |
| L1 CRITICAL | ninguém | `aifw-executor` | testes e gates |
| L2 FAST | ninguém: delegue direto | `aifw-executor` (Sonnet), a tarefa inteira | testes e gates |
| L2 SAFE | ninguém: delegue direto | `aifw-executor`, a tarefa inteira | `aifw-qa` |
| L2 CRITICAL | você | `aifw-executor` | `aifw-adversary`, depois `aifw-qa` |
| L3 FAST | você | `aifw-executor` | `aifw-qa`, sem adversário |
| L3 SAFE | você | `aifw-executor` | `aifw-adversary`, depois `aifw-qa` |
| L3 CRITICAL | você | `aifw-executor`, chamado com o modelo do topo (`model: opus` ou superior) | `aifw-adversary`, depois `aifw-qa` |

| Subagente | Modelo | Esforço | Papel |
| --- | --- | --- | --- |
| `aifw-explorer` | haiku | low | busca só de leitura no código |
| `aifw-quick` | haiku | low | executa tarefas simples, L1 FAST e L1 SAFE |
| `aifw-executor` | sonnet | medium | trabalhador principal: a maioria das tarefas |
| `aifw-security` | sonnet | high | invólucro do Neon: revisão de segurança do código, back e front |
| `aifw-adversary` | sonnet | high | invólucro do Neon: tenta provar que a mudança está errada |
| `aifw-tester` | sonnet | high | QA visual: sobe o app, testa as telas e grava prints |
| `aifw-qa` | sonnet | high | revisão: confere critérios, evidências e documentação |

- Delegue pelo nome (`subagent_type`). Não passe `model`, para valer o modelo da definição, exceto para subir: em L3 CRITICAL passe ao `aifw-executor` o modelo do topo (`model: opus` ou superior). A escolha não pede confirmação. Para buscar no código ou fazer uma tarefa simples que não exige inteligência, use o `aifw-explorer` ou o `aifw-quick`.
- L1: não há etapa de planejamento. Delegue a tarefa inteira ao `aifw-quick` (FAST e SAFE) ou ao `aifw-executor` (CRITICAL), que planejam a própria execução. A revisão é por testes e gates.
- L2 FAST e L2 SAFE: também sem planejamento. Delegue a tarefa inteira ao `aifw-executor`, que planeja e executa. L2 FAST é revisado só por testes e gates; L2 SAFE, pelo `aifw-qa`.
- L2 CRITICAL e L3: você planeja (arquivos, passos, verificações, divisão em tarefas pequenas), delega cada tarefa ao executor da tabela e confere a entrega antes de chamar os revisores. Tarefas independentes podem ir em paralelo.
- Revisores: o `aifw-qa` revisa toda tarefa L2 SAFE, L2 CRITICAL e L3. O `aifw-adversary` roda antes dele (em paralelo com o `aifw-security`, quando este roda) em L2 CRITICAL, L3 SAFE e L3 CRITICAL; L2 SAFE e L3 FAST usam só o `aifw-qa`. L1 e L2 FAST não têm revisor; testes e gates continuam. Sem pasta de mudança (L2/L3 de risco baixo ou médio não criam uma), não há `independent-review.md`: avise aos revisores que não há arquivo; eles devolvem a mesma seção (`## Security` / `## Adversário` / `## Tester` / `## QA`) e a linha `Resultado:` na resposta, e você relata à pessoa.
- Revisores por gatilho (ADR-0069): o contexto do avaliador acrescenta o `aifw-security` no nível CRITICAL ou com diff em código sensível (auth, sessão, formulários, API, dados, segredos, rede, hook, permissões), em qualquer classe, e o `aifw-tester` com UI no diff. Ordem: `aifw-security` e `aifw-adversary` em paralelo, depois `aifw-tester`, depois `aifw-qa`, só os que a cascata e os gatilhos pedem.
- Neon (ADR-0069): o `aifw-security` e o `aifw-adversary` levam o pacote ao modelo de `spec.review.externalModel` no `aifw.yaml` pelo Antigravity CLI (`agy --mode plan`). Se um deles devolver `Neon indisponível` (sem `agy`, sem login ou erro), chame o mesmo subagente de novo com `model: opus` e a instrução "revise você mesmo", repetindo na segunda chamada a instrução de revisão em paralelo (se havia); a resposta de indisponível não é revisão e não conta como rodada.
- Perfil de revisão (ADR-0046): em L3 SAFE, a única combinação com adversário e nível abaixo de CRITICAL, antes de delegar, escreva no chat a linha `Perfil de revisão: completo`, `interface` ou `texto` e siga sem perguntar; a pessoa pode barrar se discordar. `interface` é mudança só de estilo, layout ou componente visual, sem lógica, dados nem autenticação. `texto` é mudança só de docs, mensagens e comentários que pessoas leem; o que um agente ou o hook lê como regra (skill, subagente, política, spec) é comportamento e fica em `completo`. Em `interface` e `texto`, chame só o `aifw-qa`; no brief, diga o perfil e passe o plano. Em `interface`, nomeie também as skills de front end que ele deve carregar e, havendo como rodar a tela, peça a checagem visual. Na dúvida, e no nível CRITICAL, o perfil é `completo`: os dois revisores. O `aifw-qa` confere primeiro se o diff cabe no perfil; se não couber, devolve sem `Resultado:`, o perfil passa a `completo` e você chama o `aifw-adversary` e depois o `aifw-qa`, este com `Perfil de revisão: completo` no brief. A rodada de correção de um perfil leve volta ao `aifw-qa`.
- Governança pelo risco: o nível CRITICAL pede o plano aprovado no chat (`aifw spec request-approval`), spec e ADR, e os revisores da tabela, qualquer que seja a complexidade. Em L1 CRITICAL não há etapa de planejamento: você escreve só um plano curto, para a aprovação, e delega a tarefa inteira.
- Fora desses papéis (agentes de Workflow, Agent genérico, outra sessão), escolha o esforço pelo mesmo critério, nunca acima de `high`: planejar, revisar e papéis críticos `high`; executar e pesquisar `medium`; tarefas rápidas e busca `low`. Sem os subagentes em `.claude/agents/`, rode `aifw claude enable`; até lá, use o Agent genérico com o `model` equivalente.
- O plano entregue a quem executa nomeia arquivos, passos e verificações; quem executa não decide arquitetura. Se a tarefa exigir uma decisão que ninguém tomou, o executor devolve a dúvida a você.
- Os revisores recebem só o diff, a spec e os critérios, sem o contexto da implementação. No brief dos invólucros (`aifw-security` e `aifw-adversary`), passe o caminho absoluto exato de cada arquivo (o diff, cada delta da spec, a proposta), sem padrão nem pasta. O `aifw-adversary` faz o eixo Spec e o `aifw-qa` o eixo Standards do `code-review` (quando revisa sozinho, o `aifw-qa` faz os dois), cada um no próprio contexto e sem lançar subagentes. Cada achado precisa de prova (ônus da prova); o escopo é a spec, os critérios e o modelo de ameaça aceito, e o limite de rodadas é o do item 7 de "Mudanças e evidências". O hook nega a eles editar o projeto além do `independent-review.md` e rodar comando que escreve, commita ou muda o repositório.
- Com uma mudança aprovada ativa, o hook nega à sua sessão editar arquivos do projeto (fora de `orchestration.sessionPaths` no `permissions.yaml`, ADR-0040); subagentes, a pasta `.aifw/changes/active/` e arquivos fora do projeto seguem livres. Para corrigir um arquivo que quem executou errou, melhore o plano ou delegue de novo; subir de modelo com `model` é permitido.
- Subir de modelo é sempre permitido; descer, nunca.
- Testes e gates rodam em toda classe; revisão não substitui evidência. Quando o `aifw-qa` já gravou a evidência da suíte e do `validate` para o diff final, a sua sessão não roda a suíte completa de novo; só roda de novo se mudou algo depois dele.

## Limites da integração

Esta skill não é um servidor MCP e não troca o modelo da sessão. Se a rota recomendada divergir do modelo atual e o trabalho não puder ser delegado, informe o usuário.

Com o hook `aifw-hook` instalado, cada ação passa por `.aifw/permissions.yaml` e pelos impasses abertos: o Claude Code nega a ação ou pede confirmação ao usuário. Quando o hook negar, não contorne por outro caminho; explique o motivo e o próximo passo. `aifw hook explain --command "<comando>"` (ou `--file <caminho>`) mostra a decisão e os motivos sem executar; as regras de sessão (orquestração, delegação, pedido pendente) não entram nela. Edições nos arquivos de controle do AIFW não pedem confirmação, salvo o núcleo fixo (`.git/`, `.husky/`, `change.yaml`, `approval.md`, `.aifw/runs/`, `.aifw/impasses/`, `.claude/settings*`, `evidence/validation.json`), que o hook nega sem perguntar: a pessoa edita esses arquivos, você usa os comandos do aifw. Só a escrita real conta (citar o nome numa leitura, num heredoc ou num `git add` não conta); a leitura de arquivos de segredo é negada. Comandos que o hook não consegue ler (`eval`, `python -c`, scripts) rodam quando `opaqueCode: allow`, mas o que eles fazem continua sob as regras acima: não use um script para instalar, publicar ou fazer push que pediria confirmação. Não escreva Charter, `change.yaml` ou registros de sessão à mão: use os comandos do aifw. Rode cada verificação sozinha ou ligada por `&&`: terminar com `| tail`, `; echo` ou `|| true` esconde a falha, e o hook não conta como verificada. Rode o `git commit` em chamada própria, separado de escritas de arquivo (redirecionamento, `rm`, scripts): com elas na mesma linha e `commits: allow`, o hook nega e manda separar (com leitura ou escrita externa não liberada, segredo, ou sem `allow`, ele pede confirmação); `git push` e `gh pr create` podem vir depois dele na mesma linha. Para transferir o trabalho a outra sessão, use a skill `handoff`.

## Impasse

- Na primeira tentativa de correção que falhar, abra um caso: `aifw impasse open --id <slug> --impact <nível>`.
- Registre cada tentativa: `aifw impasse attempt --id <slug> --hypothesis ... --intervention ... --evidence <arquivos> --outcome failure|success|inconclusive`. A hipótese e a intervenção precisam ser realmente diferentes das anteriores; repetir abre o impasse na hora, salvo quando a repetição dá `success`, que resolve o caso. Caso `RESOLVED` não aceita tentativa: abra outro.
- Após 5 tentativas distintas sem sucesso (`failure` ou `inconclusive`) em L0/L1, ou 2 em L2/L3, o caso fica `OPEN` e o hook congela as mudanças. Apresente ao usuário o resultado esperado, as tentativas, o que a evidência eliminou e a regra suspeita; então use `aifw impasse review`.
- `aifw impasse decide` registra a decisão humana e só roda com a confirmação do usuário. Depois da mudança aprovada, use `aifw impasse revalidate`. A pessoa também pode rejeitar a proposta (`aifw impasse decide --reject`, o caso volta a `OPEN`) ou encerrar o caso sem revalidação (`aifw impasse close --id <slug> --reason ... --by human:<nome>`); mostre o comando e peça para ela rodar.
- Alterações no framework precisam estar dentro da autorização real do usuário, não ser uma saída improvisada para seus bloqueios.
