# Roteamento por complexidade e risco

## No Claude Code

O Claude Code não troca o modelo da sessão a pedido do AIFW. A skill `aifw-workflow` distribui planejamento, execução e revisão entre os subagentes por papel que o `aifw claude enable` instala (ADR-0038), delegando pelo nome, sem passar `model` (só para subir), para valer o modelo e o esforço da definição. A classificação tem dois eixos (ADR-0048): a complexidade da tarefa (L1, L2, L3) e o nível, que é o risco (FAST = baixo, SAFE = médio, CRITICAL = alto ou crítico). O agente principal orquestra e planeja, nunca implementa:

| Classe | Planeja | Executa | Revisa |
| --- | --- | --- | --- |
| L1 FAST | ninguém: delega direto | `aifw-quick` (haiku) | testes e gates |
| L1 SAFE | ninguém | `aifw-quick` | testes e gates |
| L1 CRITICAL | ninguém | `aifw-executor` | testes e gates |
| L2 FAST | ninguém: delega direto | `aifw-executor` (sonnet), a tarefa inteira | testes e gates |
| L2 SAFE | ninguém: delega direto | `aifw-executor`, a tarefa inteira | `aifw-qa` |
| L2 CRITICAL | agente principal | `aifw-executor` | `aifw-adversary` (Neon), depois `aifw-qa` (sonnet) |
| L3 FAST | agente principal | `aifw-executor` | `aifw-qa`, sem adversário |
| L3 SAFE | agente principal | `aifw-executor` | `aifw-adversary`, depois `aifw-qa` |
| L3 CRITICAL | agente principal | `aifw-executor`, chamado com o modelo do topo (`model: opus` ou superior) | `aifw-adversary`, depois `aifw-qa` |

O `aifw-explorer` (haiku) faz buscas só de leitura, e o `aifw-quick` também pega tarefas simples que não exigem muita inteligência. O `aifw-planner`, o `aifw-lead`, o `aifw-worker` e o `aifw-senior` deixaram de existir (ADR-0048). Governança: o nível CRITICAL pede o plano aprovado no chat, spec e ADR, qualquer que seja a complexidade; em L1 CRITICAL não há etapa de planejamento, e o agente principal só escreve um plano curto para a aprovação; L1 e L2 FAST e SAFE também não têm planejamento, e o `aifw-executor` planeja a própria execução em L2 (ADR-0055). Subir de modelo é permitido; descer, nunca. Perfil de revisão (ADR-0046): em L3 SAFE, a única combinação com adversário e nível abaixo de CRITICAL, uma mudança só de interface ou só de texto passa só pelo `aifw-qa`.

Em L2 CRITICAL, L3 SAFE e L3 CRITICAL a revisão independente tem duas etapas: o `aifw-adversary` tenta provar que a mudança está errada e só reprova com um cenário concreto que falha; sem achado provado, o `aifw-qa` confere critérios, evidências, documentação e os textos em vigor que a mudança tornou falsos. O `aifw-security` (nível CRITICAL ou diff em código sensível) roda em paralelo com o adversário na rodada 1, onde a cascata pede o adversário, e o `aifw-tester` (UI no diff) depois deles e antes do `aifw-qa`. A lista "Revisores desta mudança" do contexto do avaliador sai da cascata da classe mais esses gatilhos: o adversário e o `aifw-qa` só aparecem onde a cascata os pede (ADR-0075); o adversário e o security rodam no Gemini 4 Neon pelo Antigravity CLI, com o Claude Opus como reserva (ADR-0069). No perfil leve de L3 SAFE, declarado no chat antes de delegar, a mudança só de interface ou só de texto passa só pelo `aifw-qa` (ADR-0046); o nível CRITICAL e a dúvida mantêm os dois revisores. Em L2 SAFE e L3 FAST só o `aifw-qa` revisa, fazendo também o eixo Spec (ADR-0048); L1 e L2 FAST ficam só com testes e gates (ADR-0055). Revisão não substitui testes e gates, que rodam em toda classe. A orquestração é obrigatória em todos os níveis (ADR-0040, ADR-0048): a sessão principal planeja (em L2 CRITICAL e L3) e delega, nunca implementa. Os modelos e esforços de cada subagente estão em [Claude Code](claude-code.md#modelos).

## Avaliador de tarefas

Com `spec.assessment.mode: "on"` em `aifw.yaml` (`shadow`, o nome antigo, continua valendo) e o recurso `tasks` ligado, cada pedido da pessoa com 5 palavras ou mais é avaliado automaticamente pelo hook `UserPromptSubmit` (ADR-0031), antes de o agente ler a mensagem; segredos reconhecidos são mascarados antes do envio. `aifw change assess --task "<pedido>"` faz o mesmo à mão. A avaliação manda três perguntas independentes ao `perplexity/pplx-decider-v1.3:free`, pelo OpenRouter: risco (baixo, médio, alto ou crítico; L0–L3 nos comandos do framework), importância e complexidade. A complexidade e o risco escolhem o caminho (ADR-0048); a importância só é registrada:

O caminho é a complexidade e o nível juntos (`L2-SAFE`, `L3-CRITICAL` etc.). A complexidade vira L1 (trivial ou simples), L2 (moderada) ou L3 (alta); o nível vem do risco final: baixo (L0) é FAST, médio (L1) é SAFE, alto ou crítico (L2 e L3) é CRITICAL. A cascata de cada caminho é a tabela de [No Claude Code](#no-claude-code).

- O nível CRITICAL pede o plano aprovado no chat, spec e ADR. A importância é avaliada e registrada, mas não muda o caminho. Perfil de revisão (ADR-0046): em L3 SAFE, uma mudança só de interface ou só de texto passa só pelo `aifw-qa`.

- Com `--diff`, os fatos verificáveis do diff (autenticação, deploy, contratos, arquivos de controle) formam um piso: o risco final nunca fica abaixo dele. Um arquivo de documentação (`.md`, `.txt`, `.rst` ou sob `docs/`) não levanta o sinal de autenticação nem o de deploy, mesmo com a palavra no caminho; Constituição, `policies/` e arquivos de controle continuam contando (ADR-0075). No hook de pedidos, o diff contra o merge-base com o branch padrão (`origin/HEAD`, depois `main`, depois `master`) soma-se ao diff contra `HEAD`, então o piso sai do que a branch mudou em relação ao branch padrão somado ao que a árvore mudou em relação ao último commit; um commit que desfaz outro tira o arquivo da conta; sem branch padrão, ou nele, só contra `HEAD`. `change assess --diff` compara com `HEAD`, ou com `--base` (ADR-0076).
- Cada avaliação é gravada em `.aifw/assessments/shadow.jsonl`. `tasks` é o único recurso; os nomes antigos em `spec.assessment.features` são ignorados (ADR-0076).
- Só o texto do pedido sai da máquina, nunca código ou diff. O comando exige:
  - `openrouter` em `spec.externalAllowlist`;
  - a chave em `OPENROUTER_API_KEY`;
  - dados que não sejam `confidential` ou `restricted`.

  Sem isso, responde `unavailable` e não chama a API. Custo aproximado: US$ 0,00001 por pedido.
- `aifw assess report` mostra as perguntas, as respostas de cada pedido e os seus vereditos.
- `criticalDemoted` (no relatório, "Complexidade L3 rebaixada") mede a complexidade abaixo da esperada, não o risco. O nome fica por ser JSON público. O risco segue protegido pelo piso do diff.
- `aifw assess verdict --id 1,2 --agree --by human:<nome>`, ou `--value <caminho>` (por exemplo `L2-SAFE`), registra se você concorda. É uma aprovação humana, rodada só no seu terminal.
- **Modo ativo (ADR-0036, ADR-0037):**
  - O recurso `tasks` é sempre ativo, sem comando de ativação: cada pedido chega ao agente com o caminho (por exemplo L2 SAFE), que ele segue na tabela de modelos. Subir de modelo é permitido, descer nunca; a escolha do modelo não pede confirmação.
  - Se o serviço falhar, o agente só recebe um aviso e segue a classificação de sempre.
  - Para desligar, tire `tasks` de `spec.assessment.features`. Consulte o [ADR-0023](decisions/ADR-0023-task-assessor-shadow.md).
