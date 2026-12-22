# Mapa de regras: SKILL.md antigo -> arquivos novos

Antigo: `git show HEAD:templates/claude/skills/aifw-workflow/SKILL.md` (27.469 caracteres). Novo: `SKILL.md` (11.680 no template; a cópia instalada, com o carimbo, fica abaixo de 12.000) e `references/` `revisao.md`, `mudancas.md`, `multica.md`, `intake-impasse.md`. "Cortado" só aparece onde havia repetição; o texto restante é o mesmo, salvo as referências cruzadas.

| Antigo | Onde ficou | Corte |
| --- | --- | --- |
| Frontmatter, título e parágrafo de abertura | `SKILL.md`, igual | - |
| Entrada e escopo, 1 (raiz, versão, ajuda, executável, instalação desatualizada) | `SKILL.md`, Entrada e escopo, 1 | - |
| Entrada e escopo, 2 | `SKILL.md`, Entrada e escopo, 2 | Cortada a frase "Esta skill só existe em projetos habilitados por `/aifw new` ou `/aifw adopt`": repete a `description` do frontmatter. "Não reinicialize nem sobrescreva o control plane presente" ficou. |
| Entrada e escopo, 3 e 4 | `SKILL.md`, Entrada e escopo, 3 e 4 | - |
| Cabeçalho "O que exige a aprovação" e parágrafo do card de decisão (ADR-0049, ADR-0051) | `SKILL.md`, igual | - |
| Lista: começar mudança L2/L3 e `request-approval` | `SKILL.md`, 1.º item da lista | Movido para `mudancas.md`, "Pedido de aprovação": a espera depois do pedido, o "sim" registrado pelo `UserPromptSubmit`, "aprovo, só adiciona X" (ADR-0074), "não peça de novo", outra resposta cancela, comando de barra. No `SKILL.md` ficam o gatilho, o comando e "como última ação do turno, sem outra pergunta". O hook nega `request-approval` até a leitura de `mudancas.md`, então o texto movido é lido antes do pedido. |
| Lista: pacote novo; excluir arquivo do AIFW; push/force push/branch remota/tags/merge/deploy/publicar; serviço externo fora de `spec.externalAllowlist`; decisão humana | `SKILL.md`, itens seguintes da lista | - |
| "O hook pede confirmação nesses casos. Commits ... Segredos nunca são lidos." | `SKILL.md`, igual | - |
| "Código de saída 0 ... 1 ... 2 ... Um comando que falhou não é evidência de aprovação." | `references/mudancas.md`, começo de "Classificação, spec e validação" | Só mudou de arquivo (os códigos aparecem em `spec` e `validate`). A frase "Um comando que falhou não é evidência de aprovação" voltou ao `SKILL.md`, Regras de trabalho (rodada 1, achado 3), e saiu de `mudancas.md`. |
| Regras de trabalho, 5 itens (idioma, "sim" ao plano, push na padrão/assinatura, Auto-fix do PR 59, depois de cada merge) | `SKILL.md`, Regras de trabalho, iguais | - |
| Documentação existente e contexto (`context check`) | `references/intake-impasse.md`, "Documentação existente e contexto" | - |
| Intake e adoção, 1, 2, 3 | `references/intake-impasse.md`, "Intake e adoção" | - |
| Intake e adoção, 4 (aprovações humanas: `adopt approve` ... `impasse close`; "Nunca tente contornar") | `SKILL.md`, "Aprovação humana e impasse", 1.º item | - (fora do arquivo de apoio, como pede o design) |
| Intake e adoção, 5 (entrevista com `grilling`, `aifw intake set`) | `references/intake-impasse.md`, "Intake e adoção" | - |
| Mudanças e evidências, abertura (L0-L3 é risco, ADR-0048) | `references/mudancas.md` | - |
| ME 1 (classificar com `change classify`) | `references/mudancas.md`, ME 1 | - |
| ME 1, 1.º sub-item (contexto do avaliador, `tasks`) | `references/mudancas.md`, ME 1 | Cortado "subir de modelo é sempre permitido, descer nunca": repete "Modelos por classe" no `SKILL.md`. A frase "O hook nega a delegação sem veredito ou abaixo da cascata (ADR-0053); sem veredito, rode `aifw change assess --task "..." --diff`" passou para o `SKILL.md`, no parágrafo de abertura de "Modelos por classe", onde se delega. "Siga-a na tabela" aponta para o `SKILL.md`. |
| ME 1, 2.º sub-item (`aifw assess report`, vereditos) | `references/mudancas.md`, ME 1 | - |
| ME 2 e sub-item dos `paths` do `tasks.yaml` | `references/mudancas.md`, ME 2 | - |
| ME 3, 4, 5, 6 | `references/mudancas.md`, ME 3 a 6 | - |
| ME 7, 1.ª parte (`aifw validate --change`, hard/human, nunca remover gate) | `references/mudancas.md`, ME 7 | "Nunca remova um gate nem altere o núcleo para obter verde" voltou ao `SKILL.md`, Regras de trabalho (rodada 1, achado 3), e saiu de `mudancas.md`. |
| ME 7, sub-item "L2 exige `design.md` ... `independent-review.md`" | `references/mudancas.md`, ME 7 (arquivos exigidos) e `references/revisao.md`, "Etapas do `independent-review.md`" (como é feita a revisão, ADR-0038, ADR-0069, ADR-0046, ADR-0048) | Frase dividida em duas; "perfis leves de 'Modelos por classe'" passou a citar "Perfil de revisão", que agora é desse mesmo arquivo. |
| ME 7, etapas 1, 2 e 3 | `references/revisao.md`, "Etapas do `independent-review.md`" | - |
| ME 7, parágrafo do gate `independent-review` (rodadas, `evidence/independent-review-<n>.md`, terceira reprovação) | `references/revisao.md`, "Rodadas" | "lê essa linha" virou "lê a linha `Resultado:`" (o parágrafo deixou de vir logo depois da etapa 3). |
| ME 7, sub-item L3 (`threat-model.md`, `migration.md`, `adr`) | `references/mudancas.md`, ME 7 | - |
| ME 8 (`map build`) | `references/mudancas.md`, ME 8 | - |
| Linha `AIFW: <complexidade> <nível>` no PR | `SKILL.md`, Regras de trabalho | A frase final "Os passos da Multica depois de abrir o PR estão em 'Trabalho com a Multica'" saiu: o índice do `SKILL.md` já manda ler `multica.md` antes de `gh pr create`. |
| `aifw template copy` | `references/mudancas.md`, depois do ME 8 | - |
| Regra do hook Stop (ADR-0074, `aifw runs show`) | `SKILL.md`, Regras de trabalho | - |
| Trabalho com a Multica, abertura ("só vale com `spec.multica`") | `references/multica.md`, abertura; `SKILL.md`, índice | - |
| Multica, 4 itens (issue, abrir o PR, Merger, acompanhar o PR) | `references/multica.md`, iguais | - |
| Fechamento de uma mudança com specs, 5 itens | `references/mudancas.md`, "Fechamento de uma mudança com specs" | - |
| Modelos por classe, dois eixos / Importância / L0-L3 / "sem ela, use `change classify`" | `SKILL.md`, igual | - |
| "Você, o agente principal, é o orquestrador..." | `SKILL.md`, igual | - |
| Tabela da cascata (nove linhas) e tabela de subagentes | `SKILL.md`, iguais | - |
| "Delegue pelo nome (`subagent_type`) ..." | `SKILL.md`, 1.º item de Modelos | Rodada 1: a frase "Para buscar no código ou fazer uma tarefa simples, use o `aifw-explorer` ou o `aifw-quick`" voltou, antes de "Delegue pelo nome". "Subir de modelo é sempre permitido; descer, nunca" passou para esse item e saiu a linha avulsa, que repetia a mesma frase. |
| "L1: não há etapa de planejamento ..." e "L2 FAST e L2 SAFE: também sem planejamento ..." | `SKILL.md`, 2.º item de Modelos, fundidos | Cortado o que a coluna Planeja/Executa/Revisa da tabela já diz (quem executa, que a revisão de L1 e L2 FAST é por testes e gates e a de L2 SAFE pelo `aifw-qa`). Ficou: "ninguém planeja: delegue a tarefa inteira; quem executa planeja a própria execução; a revisão é a da tabela". |
| "L2 CRITICAL e L3: você planeja ..." | `references/mudancas.md`, "Plano e delegação" | O índice do `SKILL.md` cita esse arquivo para planejar L2 CRITICAL e L3; ler `mudancas.md` é pré-condição de `aifw spec new`, que precede o plano. |
| "O plano entregue a quem executa nomeia arquivos ..." | `references/mudancas.md`, "Plano e delegação" | - |
| "Revisores: o `aifw-qa` revisa toda tarefa ... L1 e L2 FAST não têm revisor ..." | `references/revisao.md`, "Quem revisa" | Cortada a 1.ª parte (quem revisa em cada classe): repete a coluna Revisa da tabela. Ficou "Sem pasta de mudança ... devolvem a mesma seção ... e você relata à pessoa". |
| Revisores por gatilho (ADR-0069) | `references/revisao.md`, "Quem revisa" | - |
| Neon (ADR-0069) | `references/revisao.md`, "Quem revisa" | - |
| Perfil de revisão (ADR-0046) | `references/revisao.md`, "Quem revisa" | - |
| Governança pelo risco | `SKILL.md`, igual | - |
| Fora desses papéis (esforço, `aifw claude enable`) | `SKILL.md`, igual | - |
| Os revisores recebem só o diff ... (brief, ônus da prova, hook nega edição) | `references/revisao.md`, "O brief" | "o limite de rodadas é o do item 7 de 'Mudanças e evidências'" virou "o de 'Rodadas' abaixo". |
| Edição negada à sessão (ADR-0040) | `SKILL.md`, igual | Cortado "subir de modelo com `model` é permitido": repete o item "Delegue pelo nome". |
| "Subir de modelo é sempre permitido; descer, nunca." | `SKILL.md`, dentro de "Delegue pelo nome" | Ver acima. |
| "Testes e gates rodam em toda classe; revisão não substitui evidência." | `SKILL.md`, último item de Modelos | - |
| "... Quando o `aifw-qa` já gravou a evidência da suíte ... a sua sessão não roda a suíte completa de novo" | `references/revisao.md`, "O brief", 2.º item | Mesma frase do item acima, separada da 1.ª metade, que fica no `SKILL.md`. |
| Limites da integração, 1.º parágrafo (não é MCP, não troca o modelo) | `SKILL.md`, igual | - |
| Limites da integração, 2.º parágrafo | `SKILL.md`, igual | A frase "Rode cada verificação sozinha ou ligada por `&&` ..." foi para a lista de Regras de trabalho (a "verificação sem `| tail`" do design); no parágrafo ficaram as demais regras, com o mesmo texto. |
| Impasse, 1 (abrir caso na primeira correção que falhar) | `SKILL.md`, "Aprovação humana e impasse", 2.º item | - |
| Impasse, 2 a 5 | `references/intake-impasse.md`, "Impasse" | - |

## Rodada 1 (revisão independente)

- Índice do `SKILL.md`: `mudancas.md` antes de implementar, validar ou concluir qualquer mudança (com ou sem spec), além de `spec new|request-approval|archive` e do planejamento; `intake-impasse.md` antes de qualquer `aifw impasse`, além do intake e da adoção. O índice diz que o hook só nega os passos dele e que a leitura nos demais casos é obrigação do agente.
- Voltaram ao `SKILL.md` (valem para toda tarefa): não remover gate, comando que falhou não é aprovação, usar `aifw-explorer`/`aifw-quick`; a frase de `aifw hook explain` cita a leitura obrigatória entre as regras de sessão.
- Para caber (template em 11.700): saíram repetições ("ninguém: delegue direto" na tabela, "(Haiku)"/"(Sonnet)" já na tabela de subagentes, "código opaco" e "segredo" repetidos em Limites, "Nunca tente contornar" repetido em Limites) e frases foram enxugadas, sem regra perdida. "Em L1 CRITICAL não há etapa de planejamento" foi fundida em "Onde a tabela diz que ninguém planeja"; "passe o modelo do topo" em L3 CRITICAL fica na linha da tabela.
