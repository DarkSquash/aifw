# Proposal — Cortes e decisões (auditoria geral, etapa 3)

## Intent

A auditoria geral de 2026-12-18 deixou para o dono os itens que não eram bug com correção óbvia: recursos sem leitor, endurecimento fora do modelo de ameaça (ADR-0034, ADR-0037) e três comportamentos com mais de uma saída possível. As etapas 1 e 2 (PR 55 e PR 56, ADR-0074 e ADR-0075) corrigiram os bugs. Esta mudança aplica as escolhas que o dono confirma ao aprovar este plano: cortar o que não serve e fixar os três comportamentos.

Os achados têm id (`sec-5`, `specs-10`...). O detalhe de cada um está no relatório da auditoria e no arquivo de achados que o orquestrador passa a quem executa.

## Scope

Cortes:

1. Prova por commit assinado (sec-5, sec-6, adopt-6, adopt-12): sai `signing.py` e as três checagens (Charter, adoção e decisão de impasse), e assinar um commit deixa de pedir confirmação. A chave `approvals.requireSignedCommit` continua aceita e passa a ser ignorada.
2. Resolvedor de autoridade: saem `policy.py`, os comandos `resolve build` e `resolve check`, `.aifw/effective-policy.json`, `.aifw/framework.lock.yaml` e os dois schemas. Nenhum código lê esses arquivos. `policies/core.yaml` e a Constituição ficam como estão.
3. Recursos do avaliador fora de `tasks` (assess-7, assess-10): saem os recursos `impasse`, `intake` e `traceability`, com os avisos `weakAnswers` e `weakTraces`, e o critério de ativação do relatório. `spec.assessment.mode` passa a aceitar `on`; `shadow` continua valendo.
4. Snapshot de contexto e drift (adopt-9): sai o `context index --write`, a comparação com o snapshot e o achado `DOCUMENT_CHANGED`. As chaves de front matter sem leitor (`scope`, `intents`, `required`) deixam de ser validadas. O `context check` fica como verificador de referências.
5. Peso morto: a pasta `evals/`, o schema e o template `change-case`, e a sondagem de WSL do `aifw doctor` (win-11).

Comportamentos:

6. Revisão reprovada em projeto novo (specs-10): o scaffold e o profile python criam o gate `independent-review` como `hard`, como já é neste repositório e como a skill descreve.
7. Base do piso de risco do diff (assess-4): o hook de pedidos compara com o merge-base do branch padrão; sem branch padrão, com `HEAD`.
8. Limite do impasse (specs-8): toda tentativa sem sucesso conta no limite, não só `failure`.

Documentação:

9. ADR-0076, CHANGELOG, docs, skill e catálogo alinhados; referência da CLI regenerada.

## Non-goals

- Cortar os campos da descoberta sem leitor (adopt-11): mudaria o retrato da adoção e obrigaria todo projeto adotado a refazê-la de novo, logo depois da etapa 2.
- Parar de versionar o `PROJECT_MAP.md` ou tirar o gate `project-map`.
- Tirar opções aceitas hoje por compatibilidade (`spec sync --dry-run`, `spec show`, `--json`).
- Mexer em `policies/core.yaml` ou na Constituição.
- Reaprovar o Charter e refazer a adoção deste repositório: são aprovações da pessoa, no terminal dela, depois do merge.
- Sobras do caminho do hook (sec-4, sec-7, sec-12, hooks-6, hooks-12, win-8, win-10), dividir `hooks.py`, assets no pacote e comandos novos (etapa 4).

## Acceptance

- A1. Projeto com `approvals.requireSignedCommit: true`, Charter aprovado em commit sem assinatura: `aifw intake status` dá `charterApproved` verdadeiro. Adoção aprovada sem assinatura não fica `invalid` por causa da assinatura. Caso de impasse resolvido com decisão humana sem assinatura não congela edições. `git commit -S` não pede confirmação. `python/aifw/signing.py` não existe e nenhum módulo o importa.
- A2. `aifw resolve check` e `aifw resolve build` saem com erro de uso. `aifw init` não cria `.aifw/effective-policy.json` nem `.aifw/framework.lock.yaml`. Projeto antigo que ainda tem os dois arquivos roda `aifw doctor` e `aifw validate` sem erro por causa deles. `python/aifw/policy.py`, `schemas/effective-policy.schema.json` e `schemas/framework-lock.schema.json` não existem.
- A3. Com `features: [tasks, impasse, intake, traceability]`, `aifw impasse attempt`, `aifw intake status` e `aifw spec analyze` não chamam o serviço e não trazem `assessment`. `aifw assess report --feature intake` é recusado. O relatório não traz `criteria` nem `criteriaMet` e mantém `criticalDemoted`. `mode: on` liga o avaliador e `mode: shadow` continua ligando.
- A4. `aifw context index --write` é recusado como opção desconhecida. Editar um documento depois de um `context check` não gera achado. Front matter com `required: "sim"` não gera achado. Um `context-index.json` antigo no projeto não muda o resultado. Referência quebrada e referência restrita continuam sendo achados.
- A5. `evals/`, `schemas/change-case.schema.json` e `templates/change-case.yaml` não existem e nenhum arquivo versionado os cita, fora ADRs, CHANGELOG e mudanças arquivadas. `aifw doctor` não inicia `wsl.exe` e o relatório não tem a chave `wsl`.
- A6. Projeto criado por `aifw init`, com e sem `--python`: mudança L2 com `independent-review.md` em `Resultado: reprovado` sai bloqueada no `validate --change` e o `spec archive` recusa.
- A7. Branch de trabalho com um commit que altera `CONSTITUTION.md` e árvore limpa: o pedido seguinte chega com piso L3. Repositório sem branch padrão: o piso sai do diff contra `HEAD`, sem erro.
- A8. Caso de impasse L2 com duas tentativas distintas `inconclusive`: fica `OPEN` com `distinct-attempt-limit`. Caso L0 com cinco: idem.
- A9. Suíte completa passando no Windows e no Linux, `ruff check` e `ruff format --check` limpos, `aifw context check`, `aifw map check` e `aifw secrets scan` passando neste repositório, `docs/cli-reference.generated.md` atualizado e o `.aifw/permissions.yaml` e o `aifw.yaml` deste repositório sem as chaves cortadas.
