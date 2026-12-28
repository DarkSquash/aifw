# ADR-0091: Mapa do projeto aprovado no intake

- Status: accepted; os itens 2 e 3 foram revistos em parte pelo [ADR-0101](ADR-0101-blueprint-review.md)
- Date: 2026-12-24
- Impact: L2
- Change: `project-blueprint`, PRAC-54
- Emenda: o [ADR-0102](ADR-0102-intake-chat-approval.md) deixa a aprovação do item 3 ser dada no chat, junto com a adoção.

## Contexto

O intake cobrava problema, público, resultado, escopo, dados, autonomia e documentos (ADR-0088). Restrições, tecnologia, padrões e ordem de entrega não eram cobrados, e padrões acabavam definidos no meio do projeto. O objetivo é definir o projeto inteiro no começo.

## Decisão

1. docs/project-blueprint.md, a partir do modelo `project-blueprint.md`, guarda o que foi decidido em sete áreas. O `PROJECT_MAP.md` continua gerado e mostra o que existe.
2. O intake ganha a avaliação `project-blueprint`, para projeto novo e existente. As seções exigidas saem dos títulos `##` do modelo; o comando só vê seção vazia (ADR-0076).
3. `intake approve` exige o mapa preenchido: uma aprovação para o Charter e o mapa. Depois o mapa é um documento vivo, atualizado pela mudança que altera uma decisão dele.
4. Projeto novo não começa código antes da aprovação; projeto existente só recebe aviso. A regra fica nas skills, sem trava no hook.
5. O mapa fica fora dos fatos da descoberta, para não deixar a adoção `stale`.

## Alternativas descartadas

- Campos novos no Charter: rígido, e cada ajuste reabriria a aprovação.
- Só melhorar o texto da entrevista: nada avisaria quando o mapa falta.
- Trava no hook: o hook protege contra engano, e a trava barraria preparação legítima.

## Consequências

- Todo projeto com intake completo volta a incompleto até ter o mapa; é aviso, e o Charter aprovado continua aprovado.
- A regra do projeto novo depende de o agente segui-la.
- Um docs/project-blueprint.md com outro uso sai `invalid` (ver [migrations](../migrations.md)).

## Reversão

Reverter o commit do squash. Os mapas escritos ficam como documentos comuns.
