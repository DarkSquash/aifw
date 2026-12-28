# ADR-0076: Cortes e decisões (auditoria geral, etapa 3)

- Status: accepted; o que ficou de `assess report` e `assess verdict` foi revisto pelo [ADR-0088](ADR-0088-intake-documents.md); o limite de tentativas do impasse em L2 e L3 foi revisto pelo [ADR-0099](ADR-0099-attempt-limit-five.md); o corte da avaliação das respostas por um modelo foi revisto em parte pelo [ADR-0101](ADR-0101-blueprint-review.md)
- Date: 2026-12-20
- Impact: L2
- Change: `audit-cuts-decisions`, PRAC-23

## Contexto

A auditoria geral de 2026-12-18 deixou para o dono os itens que não eram bug com correção óbvia. As etapas 1 e 2 ([ADR-0074](ADR-0074-audit-hook-reliability.md) e [ADR-0075](ADR-0075-audit-cli-specs-adoption.md)) corrigiram os bugs. Sobraram dois grupos, conferidos no código da `main` em `3bfd952`:

- recursos sem leitor ou que endurecem contra um agente malicioso, fora do modelo de ameaça desde o [ADR-0034](ADR-0034-hook-indirect-code.md) e o [ADR-0037](ADR-0037-agent-autonomy.md): a prova por commit assinado, o resolvedor de autoridade, três recursos do avaliador em modo sombra, o snapshot de contexto, a pasta `evals/` e a sondagem de WSL do `doctor`;
- três comportamentos com mais de uma saída possível, que o ADR-0075 deixou para esta etapa: revisão reprovada em projeto novo, a base do piso de risco do diff e a tentativa inconclusiva no limite do impasse.

O dono escolheu cortar o primeiro grupo e fixar os três comportamentos ao aprovar o plano da mudança.

## Decisão

### Cortes

1. **Prova por commit assinado.** Sai `signing.py` e as três checagens que o usavam: Charter (`intake status`), adoção (`adopt status`) e decisão de impasse (o hook voltava o caso a `HUMAN_REVIEW`). `git commit -S` e afins passam a ser um commit comum para o hook, sem pedido de confirmação. A prova defende contra um agente que forja aprovação, fora do modelo de ameaça, e o merge por squash já a tirava do Charter e da adoção. Substitui a parte de assinatura do [ADR-0020](ADR-0020-decision-files-and-evidence.md) e do ADR-0037.
2. **Resolvedor de autoridade.** Saem `policy.py`, `aifw resolve build`, `aifw resolve check`, os arquivos gerados `.aifw/effective-policy.json` e `.aifw/framework.lock.yaml` e os schemas dos dois. Nenhum código lia esses arquivos; o `init` só os gravava. A hierarquia de autoridade continua como conceito em `docs/authority.md`, sem comando que a calcule.
3. **Recursos do avaliador fora de `tasks`.** Saem os recursos `impasse`, `intake` e `traceability`, com os avisos `weakAnswers` (no `intake status`) e `weakTraces` (no `spec analyze`), o critério de ativação do relatório (`criteria`, `criteriaMet`) e o aviso de relatório pronto no início de sessão. Os três só registravam, mandavam texto do Charter e das specs a um serviço externo, e na etapa 2 os dois traços fracos apontados eram falsos. `criticalDemoted` fica. `assess report` e `assess verdict` só aceitam `--feature tasks`, e `assess verdict --value` só aceita os caminhos (`L2-SAFE` etc.). Substitui a parte de recursos sombra e de critério de ativação do [ADR-0024](ADR-0024-impasse-repeat-shadow.md), [ADR-0027](ADR-0027-intake-answers-shadow.md), [ADR-0028](ADR-0028-traceability-shadow.md), [ADR-0032](ADR-0032-routing-activation.md) e [ADR-0036](ADR-0036-assessor-active.md).
4. **Snapshot de contexto.** Sai `context index --write`, a comparação com `.aifw/context-index.json`, o achado `DOCUMENT_CHANGED` e o schema do índice. `context index` e `context check` devolvem o mesmo inventário (`build_index`) e só acusam referência quebrada ou restrita e front matter malformado; as chaves `scope`, `intents` e `required`, sem leitor desde o [ADR-0065](ADR-0065-remove-context-select.md), deixam de ser validadas. O gate `context-integrity` cita `aifw context check` como evidência. Nenhum projeto conhecido versionava o snapshot. Substitui a parte de snapshot do [ADR-0012](ADR-0012-context-intelligence.md).
5. **Peso morto.** Saem a pasta `evals/` (relatórios antigos de roteamento), `schemas/change-case.schema.json` e `templates/change-case.yaml`, e a sondagem de WSL do `aifw doctor`, com as chaves `wsl` e `guidance` do relatório. No WSL roda-se o `doctor` instalado lá. O nome de artefato `change-case` em `routing.py` fica.

### Comportamentos

6. **Revisão reprovada em projeto novo.** O scaffold e o profile python criam o gate `independent-review` como `hard`: `Resultado: reprovado`, ou a falta da linha, bloqueia o `validate --change` e o `spec archive`; `aifw validate --level L2` sem `--change` também bloqueia enquanto houver mudança L2 ou L3 ativa, aprovada ou não, e aponta o `--change` de cada uma. É o que este repositório já usa e o que a skill descreve. `session-conformance` não muda: `audit` no scaffold, `hard` no profile python. Projetos existentes não mudam, porque o gate deles já está gravado.
7. **Base do piso do diff.** O hook de pedidos soma o diff contra o merge-base de `HEAD` com o branch padrão (`origin/HEAD`, depois `main`, depois `master`) ao diff contra `HEAD`, então o piso pega também o que já foi commitado na branch de trabalho. Sem branch padrão, sem commits, sem git ou no próprio branch padrão, compara com `HEAD`, como antes. `change assess --diff` sem `--base` e o `--base` manual não mudam. O piso nunca fica abaixo do piso contra `HEAD`: o piso sai do que a branch mudou em relação ao branch padrão somado ao que a árvore mudou em relação ao último commit; um commit que desfaz outro tira o arquivo da conta.
8. **Limite do impasse.** Toda tentativa sem sucesso conta no limite, `failure` e `inconclusive`. Duas tentativas distintas inconclusivas em L2/L3, ou cinco em L0/L1, abrem o caso com `distinct-attempt-limit`.

### O que continua aceito por compatibilidade

- `approvals.requireSignedCommit` continua no schema de `permissions.yaml` e é ignorada.
- Os nomes antigos `impasse`, `intake`, `traceability` (como já `decisions` e `context`) em `spec.assessment.features` são aceitos e ignorados.
- `spec.assessment.mode` aceita `on`; `shadow` continua valendo como sinônimo. No `aifw.yaml`, escreva `mode: "on"` com aspas: leitores YAML 1.1 leem `on` sem aspas como verdadeiro.
- Arquivos antigos `.aifw/effective-policy.json`, `.aifw/framework.lock.yaml` e `.aifw/context-index.json` não fazem nada falhar; ficam sem leitor e podem ser apagados.

## Fora desta etapa

- Os campos da descoberta sem leitor: cortá-los mudaria o retrato da adoção e obrigaria todo projeto adotado a refazê-la.
- `PROJECT_MAP.md` continua versionado e o gate `project-map` fica.
- `spec sync --dry-run`, `spec show` e `--json` ficam: a skill e as pessoas os usam.
- `policies/core.yaml` e a Constituição ficam como estão; emendar a Constituição tem rito próprio. Sobra conhecida: `policies/core.yaml` ainda lista `evidence: [effective-policy]` numa regra, e a Constituição ainda cita effective policy e locks como artefatos compilados.
- Reaprovar o Charter e refazer a adoção deste repositório: são aprovações da pessoa, no terminal dela, depois do merge.
- Sobras do caminho do hook, dividir `hooks.py`, assets no pacote e comandos novos (etapa 4).

## Consequências

- Projeto que contava com a prova por commit assinado perde essa barreira. É endurecimento contra agente malicioso, fora do escopo desde o ADR-0034.
- Script que chama `aifw resolve build/check`, `aifw context index --write` ou `aifw assess report/verdict --feature` com outro recurso que não `tasks` passa a falhar com erro de uso.
- Quem lia `wsl` ou `guidance` no JSON do `doctor`, `weakAnswers` no `intake status`, `weakTraces` no `spec analyze` ou `criteria` no relatório do avaliador não os acha mais.
- Projeto criado daqui em diante é bloqueado por revisão reprovada ou sem a linha `Resultado:`.
- Caso de impasse com tentativas inconclusivas pode abrir antes do que abria.
- Na branch de trabalho, o piso sai do que a branch mudou em relação ao branch padrão somado ao que a árvore mudou em relação ao último commit; um commit que desfaz outro tira o arquivo da conta.

## Reversão

Reverter o commit do squash. Nenhum dado de projeto é migrado: os arquivos apagados eram gerados ou sem leitor, e os logs em `.aifw/assessments/` não são tocados.
