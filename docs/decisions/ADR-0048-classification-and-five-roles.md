# ADR-0048: Classificação L1/L2/L3 por FAST/SAFE/CRITICAL e orquestração com cinco papéis

- Status: accepted; o item 7 sobre `assess verdict` foi revisto pelo [ADR-0088](ADR-0088-intake-documents.md)
- Date: 2026-11-29
- Impact: L3
- Supersedes: ADR-0042 (cascata por complexidade, papéis planner, lead, worker e senior)
- Amends: ADR-0040 (mensagem de orquestração), ADR-0046 (perfil de revisão), ADR-0037 (aprovação pelo chat)
- Emenda: pela ADR-0074 o L3 CRITICAL chama o `aifw-executor` com o modelo do topo (`model: opus` ou superior), e o agente principal não tem modelo nomeado.

## Contexto

A cascata do ADR-0042 tinha quatro caminhos pela complexidade e dois coordenadores Sonnet que lançavam workers Haiku, com latência de três níveis e Haiku implementando em L2 e L3. A pessoa quer uma classificação em dois eixos, o Sonnet como trabalhador principal, o Haiku só no leve, e o Opus da conversa como orquestrador e planejador. Também não dá para operar o projeto pelo chat do projeto se o hook só aceita o "sim" digitado no terminal local.

## Decisão

1. Eixos. Complexidade: L1 (trivial ou simples), L2 (moderada), L3 (alta). Nível, que é o risco final (com o piso do diff): FAST (baixo, L0), SAFE (médio, L1), CRITICAL (alto ou crítico, L2 e L3). O caminho é a junção, como `L2-SAFE`. A importância continua só registrada. L0–L3 nos comandos do framework (`--level`, `change.yaml`, gates, Constituição) continua sendo o impacto, isto é, o risco; as classes FAST/WORK/BRAIN do roteamento (`route explain`, Constituição) também não mudam, mesmo que FAST apareça nos dois vocabulários.
2. Cascata (planeja / executa / revisa):

   | Caminho | Planeja | Executa | Revisa |
   | --- | --- | --- | --- |
   | L1 FAST | ninguém | `aifw-quick` (Haiku) | testes e gates |
   | L1 SAFE, L1 CRITICAL | ninguém | `aifw-executor` (Sonnet) | testes e gates |
   | L2 FAST | Opus | `aifw-quick` | `aifw-qa` |
   | L2 SAFE | Opus | `aifw-executor` | `aifw-qa` |
   | L2 CRITICAL | Opus | `aifw-executor` | `aifw-adversary`, depois `aifw-qa` |
   | L3 FAST | Opus | `aifw-executor` | `aifw-qa` |
   | L3 SAFE | Opus | `aifw-executor` | `aifw-adversary`, depois `aifw-qa` |
   | L3 CRITICAL | Opus | `aifw-executor` chamado com `model: opus` | `aifw-adversary`, depois `aifw-qa` |

3. O Opus da conversa orquestra e planeja (só em L2 e L3) e nunca implementa; o Haiku também serve de `aifw-explorer` e para tarefas simples. Subir de modelo é permitido; descer, nunca.
4. Papéis: `aifw-explorer` (haiku, low), `aifw-quick` (haiku, low), `aifw-executor` (sonnet, medium), `aifw-adversary` (opus, high), `aifw-qa` (sonnet, high). Saem `aifw-planner`, `aifw-lead`, `aifw-worker` e `aifw-senior`. `aifw claude enable` apaga as cópias instaladas, guardando uma editada como `.bak`, e `claude check` avisa se restar alguma. O aviso do limite de aninhamento (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH`) sai, porque nenhum subagente lança outro.
5. Governança pelo risco: o nível CRITICAL pede o plano aprovado no chat, spec e ADR, em qualquer complexidade. Em L1 CRITICAL não há etapa de planejamento; o Opus só escreve um plano curto para a aprovação e delega a tarefa inteira (interpretação nossa, para não afrouxar o ADR-0042 item 4).
6. Perfil de revisão (ADR-0046): passa a valer só em L3 SAFE, a única combinação com adversário e nível abaixo de CRITICAL.
7. O caminho no JSON e nos comandos tem o formato `L2-SAFE`. Os valores antigos (FAST, WORK, PLANNED, CRITICAL) deixam de ser aceitos em `assess verdict`; entradas antigas de `shadow.jsonl` continuam legíveis, mas não batem com o novo vocabulário. `criticalDemoted` e `pathBelowExpected` mantêm o nome (JSON público) e medem a complexidade L3 rebaixada.
8. Aprovação pelo chat do projeto. O hook `UserPromptSubmit` reconhece dois envelopes que carregam as palavras da própria pessoa em uma thread do Claude Projects ou no Remote Control: um `<wake>` com uma única `<message trigger="true" from="human" trust="principal">`, e as `<cited author="user" id="cmsg_..." at="...">` de um `<coordinator-relay>`, lidas só antes do `<note>`, fora do `<session-context>` e só as enviadas depois do pedido de aprovação (`requestedAt`), pois um relay traz mensagens antigas. Qualquer outra mensagem que comece por tag (relatórios de subagentes, mensagens de outros agentes, o texto do coordenador) continua automática e não aprova nem cancela. O texto extraído passa pelas mesmas regras de aprovação e de resposta que o chat local, e o `approval.md` registra o canal.

## Consequências

- Menos níveis de subagente e menos latência; o Sonnet implementa em vez do Haiku.
- A estimativa de complexidade errada continua escolhendo a cascata errada; subir de modelo continua permitido.
- Quem tem os subagentes antigos instalados precisa rodar `aifw claude enable` (e dar `git pull`/reinstalar o aifw).
- O hook confia no formato dos envelopes do Claude Projects; se o formato mudar, a aprovação pelo chat do projeto deixa de ser reconhecida e a pessoa pode aprovar pelo chat local. Falha para o lado seguro: nada é aprovado por engano.
- Os nomes FAST em dois vocabulários (classe de roteamento e nível) exigem o texto explicar a diferença.
- Rollback: reverter a mudança; volta a cascata do ADR-0042.
