# CLI do AIFW

A CLI é o **plano de controle** do framework: uma camada pequena que lê fontes versionadas, aplica regras determinísticas e escreve apenas artefatos explicitamente gerados. Ela não é o produto nem obriga o usuário a “programar pelo terminal”; agentes e CI podem chamá-la em segundo plano.

## Comandos

| Comando | Efeito |
| --- | --- |
| `init` | cria manifesto, Charter, catálogo, policies locais e mapa sem sobrescrever |
| `adopt analyze/apply/status/approve` | cria e confirma o baseline factual de projeto existente |
| `spec new/list/show/status` | cria e acompanha mudanças isoladas |
| `spec validate/analyze/sync/archive` | valida deltas/trace, faz preview e archive atômico |
| `spec request-approval` | marca a mudança L2/L3 como aguardando a resposta da pessoa ao plano no chat (ADR-0037) |
| `spec approve` | vincula aprovação humana e registro interno a L3, pelo terminal da pessoa |
| `intake status` | mostra decisões humanas e avaliações técnicas do agente |
| `intake request-approval` | pede no chat um "sim" que aprova descoberta, Charter e mapa; falha com `NOT_READY` se faltar algo |
| `intake approve` | reserva no terminal da pessoa: exige o mapa do projeto preenchido e a conferência dele sem reprovação (`.aifw/intake-review.md`), persiste a aprovação e atualiza propósito/PROJECT_MAP |
| `map build/check` | compila/verifica PROJECT_MAP |
| `change classify` | explica L0–L3, artefatos e a complexidade sugerida |
| `validate` | roda gates do nível informado |
| `impasse open/attempt/status/review/decide/revalidate` | registra tentativas de correção e congela mudanças ao atingir o limite |
| `intake set` | grava uma decisão no Charter; editar um Charter aprovado o reabre |
| `template list/copy` | cria documentos a partir dos templates |
| `secrets scan` | procura segredos nos arquivos do projeto (e no histórico do git com `--history`), sem mostrar os valores |
| `context index/check` | inventaria os documentos e confere se links, dependências e fontes locais existem e ficam no projeto, sem gravar nada |
| `change assess` | avaliador de tarefas: avalia um pedido e registra o caminho |
| `runs show` | resume as sessões gravadas contra as regras do fluxo |
| `claude install/enable/check/projects` | comando `/aifw`, skill `my-style` e hook das skills obrigatórias, ativação por projeto, diagnóstico da integração e texto para as instruções de um Claude Project |
| `doctor` | diagnostica Python, Git e a integração com o Claude Code |

## Seleção de stack no `init`

O profile principal pode ser escolhido com um nome curto no próprio comando:

```powershell
aifw init --id app --name "Projeto" --existing
aifw init --id api --name "API" --python
```

`--python` ativa o profile `python`, o único que existe. Para outras stacks, omita a flag: o `init` configura o gate `tests` pela stack da raiz, e os demais ficam em `.aifw/gates.yaml`. Sem ela, o projeto continua com `profiles: []` para que discovery e Project Intake recomendem a stack na entrevista, antes da aprovação do mapa.

`--json` oferece saída estável para adapters/CI. Código 0 significa operação válida; código 2 significa condição verificada mas não pronta/aprovada, como map stale, intake humano ou técnico incompleto, gates bloqueados ou um erro `BLOCKED` (mudança com bloqueios de validação ou rastreabilidade, validação ausente ou defasada antes do archive), `APPROVAL_REQUIRED` (aprovação fora do terminal da pessoa) ou `IMPASSE_OPEN`; código 1 representa erro de contrato/comando, como `NOT_READY`, `MANIFEST_INVALID` ou `POLICY_CONFLICT`. Em `intake status`, `ready` se refere à aprovação humana do Charter e `complete` ao processo inteiro, incluindo `agentAssessments`.

## Raiz do projeto

A CLI procura o `aifw.yaml` na pasta corrente e nas de cima, como o hook: um comando rodado numa subpasta age na raiz do projeto (ADR-0075). Sem `aifw.yaml` em nenhuma delas, só rodam `init`, `doctor`, `template list`, `claude install`, `claude projects`, `secrets scan` e `change classify` sem `--diff`; os outros falham com `NOT_READY` e pedem `aifw init`. `init` numa pasta que já pertence a um projeto é recusado com `POLICY_CONFLICT`.

## Segurança

- init recusa overwrite e projeto dentro de projeto;
- comandos `check` e `adopt analyze` sem `--write` não escrevem;
- descoberta brownfield nunca confirma semântica ou owner automaticamente;
- `spec sync` nunca muta current specs e `archive` exige readiness revalidado;
- gate commands são arrays executados sem shell;
- working directory não pode escapar da raiz;
- caminhos e políticas permanecem explícitos;
- a CLI não envia dados a serviços externos por conta própria.

## Runtime

A CLI e o núcleo rodam em Python 3.11 ou superior, sem Node.js. Os gates de um projeto de outra stack podem exigir o runtime dela; consulte o [ADR-0011](decisions/ADR-0011-python-runtime.md) e o guia [Windows e WSL](windows-wsl.md).
