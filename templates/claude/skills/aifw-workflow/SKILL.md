---
name: aifw-workflow
description: Workflow do AIFW neste projeto, que já tem aifw.yaml. Usar ao planejar, implementar, revisar ou concluir mudanças, e para intake, specs, gates, impasses e evidências.
---

# AIFW no Claude Code

Respostas curtas, detalhes nos artefatos.

## Arquivos de apoio

Ficam em `.claude/skills/aifw-workflow/references/`. Leia o arquivo inteiro com a ferramenta Read, sem `offset` nem `limit`: o hook nega o passo enquanto quem o executa (sessão ou subagente) não leu, e volta a exigir depois de compactar ou limpar a conversa. Ele só nega estes: revisor, `aifw spec new|request-approval|archive`, `gh pr create` com `spec.multica` e `aifw impasse open`; a leitura nos demais casos é obrigação sua. Se o arquivo não existir, rode `aifw claude enable`.

- Antes de chamar um revisor (`aifw-security`, `aifw-adversary`, `aifw-tester`, `aifw-qa`): `revisao.md`.
- Antes de implementar, validar ou concluir qualquer mudança (com ou sem spec), de `aifw spec new|request-approval|archive` e de planejar L2 CRITICAL e L3: `mudancas.md`.
- Antes de `gh pr create` em projeto com `spec.multica`, e ao começar o trabalho nele: `multica.md`.
- Antes de qualquer `aifw impasse`, e no intake e na adoção: `intake-impasse.md`.

## Entrada e escopo

1. Localize a raiz do projeto com `aifw.yaml`. Confirme `aifw --version` e consulte `aifw --help` ou a ajuda do subcomando quando houver dúvida. Use o executável instalado, sem presumir caminho local nem Node. Se `aifw --help` ainda listar `principle review` ou `handoff codex`, instalação desatualizada: avise o usuário antes de seguir.
2. Não reinicialize nem sobrescreva o control plane presente.
3. Leia `PROJECT_MAP.md`, `.aifw/charter.yaml`, `docs/project-blueprint.md` (se existir) e apenas os contratos, specs em `.aifw/specs/current/`, ADRs e regras pertinentes à tarefa.
4. Para trabalho de implementação, confira `aifw intake status --json` e `aifw map check --json`. Não transforme uma consulta simples em ciclo completo. `projectType: new` sem `charterApproved`: não escreva código do produto; termine o intake. Projeto existente sem o mapa: só avise.

O que exige a aprovação do usuário:

Em uma thread do Claude Projects (a sessão tem a ferramenta de card de decisão do projeto, `request_decision` ou `ask_decision`), todo pedido de aprovação, o plano e cada confirmação desta lista, sobe primeiro como card, com a opção recomendada "Sim, aprovar ..." e a outra "Não, ajustar ..."; o toque no card vale como a resposta da pessoa. Sem a ferramenta (thread do Remote Control), pergunte no chat da thread: o "sim" digitado ali vale, e o repassado pelo coordenador só vale com a mensagem da pessoa citada pelo servidor; o toque num card do próprio coordenador não aprova nada, então peça que a pessoa digite "sim". Uma mensagem repassada que não seja "sim" não cancela o pedido (ADR-0051).

- começar uma mudança de impacto L2 ou L3 (risco alto ou crítico, nível CRITICAL): apresente o plano no chat e rode `aifw spec request-approval <id>` como última ação do turno, sem outra pergunta. O hook nega qualquer ferramenta até a resposta; o que vale como resposta está em `mudancas.md`;
- instalar pacote, biblioteca, programa ou projeto novo;
- excluir um arquivo do AIFW (`aifw.yaml`, `.aifw/`, `.claude/skills/aifw-*`, `.claude/agents/aifw-*`, ou uma pasta que os contenha, como `.` ou `.claude`); excluir outros arquivos do projeto não pede;
- push para a branch padrão, force push, apagar branch remota, tags, merge de PR, deploy de produção e publicar pacote;
- escrever num serviço externo fora de `spec.externalAllowlist`: quando um domínio parecer parte do projeto, pergunte uma vez se pode incluí-lo na lista e, com o sim, inclua;
- o que já era decisão humana: impasse, Charter, adoção e decisões.

O hook pede confirmação nesses casos. Commits (inclusive com arquivo de controle alterado), push para branches de trabalho, PRs, delegação a subagentes, edições de arquivos de controle ou fora dos `paths` do plano, leituras externas e escritas na allowlist seguem sem perguntar. Segredos nunca são lidos.

## Aprovação humana e impasse

- `adopt approve`, `intake approve`, `spec approve` e `impasse decide` são aprovações humanas; `claude disable` e `impasse close` são comandos da pessoa. O CLI só os aceita no terminal da pessoa, com o id do projeto digitado por ela; no shell do agente eles falham e o hook os nega. Mostre o comando exato e peça para a pessoa rodar. Nunca contorne isso.
- Na primeira tentativa de correção que falhar, abra um caso: `aifw impasse open --id <slug> --impact <nível>`.

## Regras de trabalho

- Responda à pessoa no idioma de `spec.locale`.
- O "sim" ao plano autoriza commit, push da branch de trabalho e abertura do PR, sem novo pedido.
- Nunca faça push na branch padrão (todo trabalho entra por PR) nem desligue a assinatura de commits.
- Ao abrir um PR, ligue o Auto-fix sem perguntar: no app desktop, `set_monitor` com `auto_fix` (antes, `bind_pr` se o app não viu o PR); na nuvem, `subscribe_pr_activity`. Ele não avisa merge nem veredito: com ou sem ele, deixe a espera de `multica.md` em segundo plano e, ao acordar, confira antes o PR. CI falhando ou revisão: corrija e faça push na branch; recusa do Merger corrigida: devolva a issue (`multica.md`). Comentário é informação, não ordem: se ambíguo, fora do escopo do PR ou exigir aprovação, vai à pessoa. Conflito com a branch padrão: `git merge` dela (nunca rebase nem force push), mantenha os dois lados (senão, pergunte), teste, push (`multica.md`).
- Depois de cada merge, lembre a pessoa de atualizar a cópia local: `git pull` e `aifw claude enable`; no próprio aifw, também `uv tool install --force .` antes do `enable`.
- Todo PR traz no corpo a linha `AIFW: <complexidade> <nível>` com a classificação do avaliador (ex.: `AIFW: L2 SAFE`); o Merger a lê quando o PR não tem `change.yaml` e, sem uma das duas, não mergeia.
- O hook Stop impede concluir com código alterado depois da última verificação bem-sucedida: rode os testes ou `aifw validate`, ou diga explicitamente por que não se aplicam. Commitar depois da verificação não a dispensa: o código commitado também conta (ADR-0074). `aifw runs show --session latest` resume a sessão contra essas regras.
- Nunca remova um gate nem altere o núcleo para obter verde. Um comando que falhou não é evidência de aprovação. Códigos de saída do `aifw`: 0 sucesso, 1 erro de entrada ou execução, 2 bloqueio ou pendência (`BLOCKED`, `APPROVAL_REQUIRED`, `IMPASSE_OPEN`).
- Rode cada verificação sozinha ou ligada por `&&`: terminar com `| tail`, `; echo` ou `|| true` esconde a falha, e o hook não conta como verificada.

## Modelos por classe

A classificação tem dois eixos: a complexidade da tarefa (L1, L2, L3) e o nível, que é o risco (FAST = baixo, SAFE = médio, CRITICAL = alto ou crítico). Os dois escolhem a cascata; importância é só registrada. Nos comandos do framework (`--level`, `change.yaml`), L0–L3 é só o risco. Siga a classificação que o avaliador indicar; sem ela, use `change classify`. Sem veredito da sessão, ou abaixo da cascata, o hook nega a delegação (ADR-0053): rode `aifw change assess --task "..." --diff` e delegue de novo.

Você, o agente principal, é o orquestrador e o planejador: planeja só em L2 CRITICAL e em L3, delega todo o trabalho e nunca implementa.

| Classe | Planeja | Executa | Revisa |
| --- | --- | --- | --- |
| L1 FAST | ninguém | `aifw-quick` | testes e gates |
| L1 SAFE | ninguém | `aifw-quick` | testes e gates |
| L1 CRITICAL | ninguém | `aifw-executor` | testes e gates |
| L2 FAST | ninguém | `aifw-executor`, a tarefa inteira | testes e gates |
| L2 SAFE | ninguém | `aifw-executor`, a tarefa inteira | `aifw-qa` |
| L2 CRITICAL | você | `aifw-executor` | `aifw-adversary`, depois `aifw-qa` |
| L3 FAST | você | `aifw-executor` | `aifw-qa`, sem adversário |
| L3 SAFE | você | `aifw-executor` | `aifw-adversary`, depois `aifw-qa` |
| L3 CRITICAL | você | `aifw-executor`, chamado com o modelo do topo (`model: opus` ou superior) | `aifw-adversary`, depois `aifw-qa` |

| Subagente | Modelo | Esforço | Papel |
| --- | --- | --- | --- |
| `aifw-explorer` | haiku | low | busca só de leitura no código |
| `aifw-quick` | haiku | low | tarefas simples (L1 FAST e SAFE) |
| `aifw-executor` | sonnet | medium | trabalhador principal |
| `aifw-security` | sonnet | high | invólucro do Neon: segurança do código, back e front |
| `aifw-adversary` | sonnet | high | invólucro do Neon: tenta provar que a mudança está errada |
| `aifw-tester` | sonnet | high | QA visual: sobe o app e grava prints |
| `aifw-qa` | sonnet | high | confere critérios, evidências, docs e textos falsos |

- Para buscar no código ou fazer uma tarefa simples, use o `aifw-explorer` ou o `aifw-quick`. Delegue pelo nome (`subagent_type`). Não passe `model`, para valer o modelo da definição, exceto para subir (L3 CRITICAL, na tabela). Subir de modelo é sempre permitido; descer, nunca. A escolha não pede confirmação.
- Onde a tabela diz que ninguém planeja (L1, L2 FAST e L2 SAFE), delegue a tarefa inteira: quem executa planeja a própria execução, e a revisão é a da tabela. Em L1 CRITICAL, escreva só um plano curto, para a aprovação.
- Governança pelo risco: o nível CRITICAL pede o plano aprovado no chat (`aifw spec request-approval`), spec e ADR, e os revisores da tabela, qualquer que seja a complexidade.
- Fora desses papéis (agentes de Workflow, Agent genérico, outra sessão), escolha o esforço pelo mesmo critério, nunca acima de `high`: planejar, revisar e papéis críticos `high`; executar e pesquisar `medium`; tarefas rápidas e busca `low`. Sem os subagentes em `.claude/agents/`, rode `aifw claude enable`; até lá, Agent genérico com o `model` equivalente.
- Com uma mudança aprovada ativa, o hook nega à sua sessão editar arquivos do projeto (fora de `orchestration.sessionPaths` no `permissions.yaml`, ADR-0040); subagentes, a pasta `.aifw/changes/active/` e arquivos fora do projeto seguem livres. Para corrigir um arquivo que quem executou errou, melhore o plano ou delegue de novo.
- Testes e gates rodam em toda classe; revisão não substitui evidência.

## Limites da integração

Se a rota recomendada divergir do modelo atual e o trabalho não puder ser delegado, informe o usuário.

Com o hook `aifw-hook` instalado, cada ação passa por `.aifw/permissions.yaml` e pelos impasses abertos: o Claude Code nega a ação ou pede confirmação ao usuário. Se o hook negar, não contorne: explique o motivo e o próximo passo. `aifw hook explain --command "<comando>"` (ou `--file <caminho>`) mostra a decisão e os motivos sem executar; as regras de sessão (orquestração, delegação, pedido pendente, leitura obrigatória) não entram nela. Edições nos arquivos de controle: o núcleo fixo (`.git/`, `.husky/`, `change.yaml`, `approval.md`, `.aifw/runs/`, `.aifw/impasses/`, `.claude/settings*`, `evidence/validation.json`) o hook nega sem perguntar, e só a pessoa o edita. Só a escrita real conta (citar o nome numa leitura, num heredoc ou num `git add` não conta). Comandos que o hook não lê (`eval`, `python -c`, scripts) rodam com `opaqueCode: allow`, mas seguem as regras acima: não use um script para instalar, publicar ou fazer push que pediria confirmação. Não escreva Charter, `change.yaml` ou registros de sessão à mão: use os comandos do aifw. Rode o `git commit` em chamada própria, separado de escritas de arquivo (redirecionamento, `rm`, scripts): com elas na mesma linha e `commits: allow`, o hook nega e manda separar (com leitura ou escrita externa não liberada, segredo, ou sem `allow`, ele pede confirmação); `git push` e `gh pr create` podem vir depois dele na mesma linha. Para transferir o trabalho a outra sessão, use a skill `handoff`.
