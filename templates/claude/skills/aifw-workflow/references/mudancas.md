# Mudanças e evidências

Lido antes de implementar, validar ou concluir qualquer mudança (com ou sem spec) e de `aifw spec new`, `aifw spec request-approval` e `aifw spec archive`. A revisão independente está em `revisao.md`.

## Plano e delegação

- L2 CRITICAL e L3: você planeja (arquivos, passos, verificações, divisão em tarefas pequenas), delega cada tarefa ao executor da tabela de "Modelos por classe" do `SKILL.md` e confere a entrega antes de chamar os revisores. Tarefas independentes podem ir em paralelo.
- O plano entregue a quem executa nomeia arquivos, passos e verificações; quem executa não decide arquitetura. Se a tarefa exigir uma decisão que ninguém tomou, o executor devolve a dúvida a você.
- O plano de L2 CRITICAL e L3 segue a skill `writing-plans` e fica em `.aifw/changes/active/<id>/plan.md`; no lugar da passagem final dela para `executing-plans` ou `subagent-driven-development`, execute pela cascata.
- Todo pedido a um executor leva a linha `Skills: a, b` (as que ele carrega antes de editar) ou `Skills: nenhuma (motivo)`.

## Pedido de aprovação

Em mudança de impacto L2 ou L3 (nível CRITICAL), depois de `aifw spec request-approval <id>` o hook nega qualquer ferramenta até a resposta da pessoa: termine a resposta e espere, sem fazer outra pergunta. Um "sim" (ou "aprovo", "pode seguir") é registrado sozinho pelo hook `UserPromptSubmit` e aprova a mudança inteira; só aprova a resposta feita inteira de aprovação, então "aprovo, só adiciona X" não aprova (ADR-0074); depois disso, não peça de novo para as alterações seguintes dela. Qualquer outra resposta cancela o pedido: ajuste o plano e peça de novo. Um comando de barra não aprova nem cancela: o pedido continua esperando.

## Classificação, spec e validação

Inspecione o resultado antes de agir.

Nesta seção, nos comandos e na Constituição, L0–L3 é o impacto da mudança, isto é, o risco; não é a complexidade L1–L3 do avaliador (ADR-0048).

1. Classifique a alteração com `aifw change classify --diff` (sinais derivados dos arquivos alterados) mais os sinais reais que você observou e consulte os requisitos de L0–L3. Verifique se já existe uma mudança ativa adequada antes de criar outra.
   - Com o recurso `tasks` ligado, cada pedido do usuário chega com o contexto "AIFW, avaliador de tarefas (modo ativo): L2 SAFE" (ou outra combinação; ADR-0036, ADR-0037, ADR-0048), que traz a complexidade (L1, L2, L3), o nível (FAST, SAFE, CRITICAL, que é o risco: baixo, médio, alto ou crítico) e a cascata de subagentes dessa combinação. Siga-a na tabela de "Modelos por classe" do `SKILL.md`. A aprovação do plano no nível CRITICAL continua valendo. Se vier o aviso de indisponível, siga a classificação de sempre.
2. Para L2/L3, use `aifw spec new <id> --title ... --summary ... --level ...`. Preencha proposta, design, deltas, tarefas e traceabilidade em `.aifw/changes/active/<id>/`. L0/L1 mantêm registros e verificações proporcionais ao risco.
   - Antes do pedido de aprovação, liste nos `paths` do `tasks.yaml` tudo o que a mudança vai tocar: arquivos, pastas (`docs/`) ou padrões (`templates/*.md`), inclusive testes, documentação e CHANGELOG. Depois do "sim", editar fora deles não pede confirmação (ADR-0105), mas a lista é o contrato da mudança: mantenha-a atualizada. Para incluir um arquivo descoberto no caminho, acrescente-o ao `tasks.yaml`.
3. Preserve IDs. Use um delta por capability; `modified` e `removed` devem referenciar requisitos aceitos. Uma capability nova precisa de propósito. Consulte os schemas/templates da instalação ou do repositório do framework quando necessário; não invente campos.
4. Implemente dentro do escopo, revise referências e dependentes e execute verificações relevantes, incluindo regressões. Atualize os outros pontos afetados, inclusive documentação e artefatos derivados quando necessário.
   - Testes localizados (ADR-0104): na implementação e em cada correção, rode só os ligados à mudança (os que você alterou e os que cobrem o que mudou; ache-os com Grep pelo nome do módulo, da função ou do texto alterado). A suíte inteira roda uma vez no fim, no gate `tests` do `aifw validate`, e outra no CI do PR; num projeto sem o gate `tests` em `.aifw/gates.yaml`, a suíte inteira é só do CI obrigatório do PR. Se o código mudar depois do `validate` final, ele roda de novo. Nas classes sem `aifw-qa`, quem roda o `validate` final é a sessão principal. Exceção: mudança em configuração ou base comum dos testes permite a suíte inteira uma vez na implementação.
   - A mudança que cria ou altera uma parte coberta por um documento da lista `documents` do Charter (API, tela, operação, arquitetura) escreve ou atualiza esse documento no `path` da lista; se ele ainda não existe, parta do template.
   - A mudança que altera uma decisão de `docs/project-blueprint.md` atualiza o mapa junto, sem nova aprovação dele. Ponto adiado cujo momento chegou é perguntado à pessoa antes do plano. Nas mudanças L2/L3 com pasta, a revisão cobra isso pela linha `Mapa:` do `independent-review.md` (`revisao.md`).
5. Em mudança material de código ou design, revise o diff invocando a skill `code-review` pela ferramenta Skill; no eixo Standards, use os padrões documentados do repositório e a lista de smells da skill. Princípios são auditoria contextual: cite arquivo, impacto e evidência, respeite exceções e riscos de mau uso.
6. Registre resultados reais. Um artefato `passed` precisa apontar para um arquivo existente dentro do projeto; o arquivo de teste existir não prova que foi executado. Persista também o resultado da execução.
7. Para uma spec change, execute `aifw validate --change <id> --write --json`. Ele usa o nível e a aprovação da mudança, roda os gates, confere os artefatos exigidos pelo nível e grava `evidence/validation.json`. Sem spec change, use `aifw validate --level <nível> --json`. Hard/human bloqueados impedem declarar aprovação; audit warnings devem ser registrados.
   - L2 exige, na pasta da mudança: `design.md` com as seções de abordagem e rollback preenchidas e `independent-review.md` com o resultado da revisão independente: etapas, rodadas e linha `Resultado:` estão em `revisao.md`.
   - L3 exige, além disso: `proposal.md` com critérios de aceitação, `threat-model.md`, `migration.md` (pode dizer por que não se aplica) e um artefato `adr` com caminho em `traceability.yaml`.
8. Quando entradas do catálogo mudarem, use `map build` e confira novamente. Não edite manualmente suas projeções para esconder drift.

- `aifw template copy --name <template> --change <id>` copia o `threat-model.md` para a mudança. Um documento da lista `documents` sai com `--output <path do Charter>`: `c4.md`, `openapi.yaml`, `asyncapi.yaml`, `design-tokens.json`, `storybook.md`, `runbook.md` ou `observability.md` (`aifw template list`).

## Fechamento de uma mudança com specs

- Complete tarefas e cenários com evidências. A aprovação de L2/L3 é o registro que o hook grava da resposta do usuário (`approval.md` na pasta da mudança); não o escreva à mão.
- Use `spec status <id> --set ready`, `aifw validate --change <id> --write` e `spec archive <id>`, nessa ordem. `--set ready` e `archive` já checam deltas e rastreabilidade e citam cada bloqueio; `spec validate`, `spec analyze` e `spec sync --dry-run` servem para ver o detalhe. O archive exige essa validação sem bloqueios e recusa se a mudança ou o código mudaram depois dela: nesse caso, valide de novo. Confira o archive e as specs resultantes antes de comunicar conclusão.
- Se houver `cleanupPending`, o commit foi preservado: confira current/archive e informe o resíduo. Não repita o archive como tentativa de limpeza.
- Não edite `.aifw/specs/current/` para contornar validações. Não reduza o nível de risco ou marque evidência como aprovada para destravar um comando.
