# Threat model: alinhamento de normas e specs com recursos removidos

## Escopo e assets

Ativos protegidos: o texto normativo (Constituição §9 e §13), o Charter, as specs aceitas e a confiança de que a política escrita bate com a política que o hook aplica. A mudança só edita texto; não toca código, hook, gates, schemas nem dados.

## Diagrama e trust boundaries

Sem fluxo de dados novo. Fronteira relevante: arquivos de controle (Constituição, Charter, specs aceitas) só mudam com confirmação humana e, no caso das specs, por `aifw spec sync` depois de validação. O agente executor escreve só os deltas e documentos da pasta da mudança; as edições nos arquivos normativos acontecem depois da aprovação.

## Actors

Pessoa dona do projeto (aprova), agente orquestrador e executor (propõem e aplicam texto), revisores independentes. Sem atores externos.

## STRIDE

| ID | Categoria | Cenário | Impacto | Controle | Evidência | Risco residual | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T-001 | Spoofing | Texto afirma uma aprovação ou exceção que não existe | Baixo | A Constituição passa a negar exceção temporária; aprovação continua só humana | Texto do §9/§13 e ADR-0050 | Baixo | human:owner |
| T-002 | Tampering | Edição da Constituição ou do Charter sem aprovação | Alto | Arquivos de controle pedem confirmação; mudança L3 com plano aprovado, ADR e revisão independente; Charter reaprovado pela pessoa | `approval.md`, `independent-review.md`, `aifw intake approve` | Baixo | human:owner |
| T-003 | Repudiation | Mudança normativa sem registro | Médio | ADR-0050, `traceability.yaml`, CHANGELOG | ADR-0050 | Baixo | human:owner |
| T-004 | Information disclosure | Texto expõe segredo | Nulo | Só texto de política; a revisão confere | Revisão independente | Nulo | human:owner |
| T-005 | Denial of service | Charter reaberto bloqueia fluxos até a reaprovação | Baixo | Avisar a pessoa e rodar `aifw intake approve` logo depois | Proposal, migration.md | Baixo | human:owner |
| T-006 | Elevation of privilege | A ausência de exceção temporária no texto vira brecha se o hook não a aplicar, ou o corte do break-glass da Constituição é lido como licença | Médio | O texto novo é restritivo ("não há exceção temporária"); ação que pede confirmação exige confirmação a cada vez, como o hook já faz desde o ADR-0047 | `permissions.yaml`, testes do hook, ADR-0047 | Baixo | human:owner |

Todas as categorias STRIDE foram cobertas; não há superfície de execução nova.

## Abuse cases

Um agente poderia citar a Constituição antiga para justificar uma exceção temporária: o texto novo e o ADR-0050 fecham esse argumento. Uma spec aceita que diga mais que o código poderia induzir um agente a esperar papéis ou avisos inexistentes: os deltas são conferidos contra o código.

## Decisão e aprovação

Riscos aceitos: reabertura do Charter (T-005). Mitigados: T-001 a T-004 e T-006. Aprovador: a pessoa dona do projeto, pelo plano no chat, e `aifw intake approve` no terminal. Registro: ADR-0050. Revisão futura: se surgir necessidade real de exceção temporária, vale um novo ADR, não um retorno silencioso.
