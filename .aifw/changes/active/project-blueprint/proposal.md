# Proposal — Entrevista de início de projeto que gera um mapa aprovado

## Intent

O intake cobre o projeto inteiro em sete áreas, em projeto novo ou existente, e só fica completo com o mapa escrito em docs/project-blueprint.md e aprovado junto com o Charter.

Hoje o intake cobra problema, público, resultado, escopo, dados, autonomia e, desde a PRAC-53, documentos. Restrições, tecnologia, padrões e ordem de entrega não são cobrados, e padrões acabam definidos no meio do projeto. Decisões do dono em 2026-12-24 (PRAC-54): as sete áreas; projeto novo não começa código antes da aprovação, projeto existente só recebe aviso; um ponto pode ficar para depois se o mapa registrar quando decidir.

## Scope

1. Modelo `project-blueprint.md` com sete seções: Produto; Funcionalidades e ordem de entrega; Dados; Tecnologia e arquitetura; Padrões; Integrações, ambientes e publicação; Riscos e dúvidas em aberto.
2. `intake status` traz a avaliação `project-blueprint`: `pending` sem o arquivo, `invalid` com as seções ausentes ou vazias, `current` com todas preenchidas. O intake só fica `complete` com ela `current`.
3. `intake approve` exige o mapa `current`: uma aprovação só, para o Charter e o mapa.
4. Entrevista: em rodadas, com resposta recomendada; em projeto existente, o agente lê o código antes, preenche o que já está decidido e pergunta o que falta ou se contradiz.
5. Regras de uso nas skills: em projeto novo, nada de código antes da aprovação; consultar o mapa antes de planejar; atualizar o mapa na mudança que altera uma decisão dele; perguntar um ponto adiado quando o momento dele chegar.

## Non-goals

- Trava no hook: a regra do projeto novo fica nas skills e na resposta do `intake status`.
- Julgar a qualidade das respostas: o comando só vê seção vazia (ADR-0076).
- Reabrir a aprovação a cada edição do mapa: ele é um documento vivo, com histórico no git.
- Corrigir no código as contradições achadas na entrevista: elas viram mudanças próprias.
- Escrever o mapa e reaprovar o Charter deste repositório.

## Acceptance

- Sem o arquivo, a avaliação sai `pending`; com o modelo recém-copiado, `invalid` com as sete seções; com uma seção vazia, `invalid` só com ela; com todas preenchidas, `current`.
- `intake approve` sem o mapa `current` falha com `NOT_READY`, cita o que falta e não altera o Charter.
- Charter aprovado antes desta mudança continua com `charterApproved: true`, e o intake fica incompleto só pelo mapa.
- Criar o mapa depois de aprovar a adoção não deixa a adoção `stale`.
- O modelo sai em `aifw template list` e no pacote instalado.
- Suíte, lint, formato, `generate_cli_reference.py --check` e build passam.
