# Design — Entrevista de início de projeto que gera um mapa aprovado

## Context

Parte da `main` com o PR da PRAC-53 (`documents` no Charter) já mergeado. `assess_intake` já junta `agentAssessments` e exige todas `current` para `complete`; o mapa entra como mais uma, para projeto novo e existente. `discover_project` lista todo `docs/*.md`, então o mapa deixaria a adoção `stale` se não fosse excluído.

## Approach

1. `templates/project-blueprint.md`: sete títulos `##` fixos, cada um só com um comentário HTML que diz o que responder. A última seção traz no comentário o formato do ponto adiado: `- <ponto>: decidir antes de <momento>`.
2. `python/aifw/intake.py`: `BLUEPRINT = "docs/project-blueprint.md"` e `assess_blueprint(root)`. As seções exigidas saem dos títulos `##` do modelo, para não duplicar a lista. Tira os comentários HTML e separa o texto pelos títulos `##` exatos, sem diferenciar maiúsculas (`specs.has_content` procura por trecho e confundiria um subtítulo com uma seção). Seção com só subtítulos conta como vazia. Devolve o mesmo formato das outras avaliações (`id`, `owner`, `blockingHumanApproval: true`, `status`, `artifact`, `reason`, `nextAction`). Arquivo ilegível sai `invalid`, sem derrubar o comando, porque o hook de início de sessão o chama.
3. `assess_intake` acrescenta a avaliação nos dois tipos de projeto e só sugere `intake approve` com o mapa `current`. `approve_workspace` exige o mapa antes de gravar; `approve_charter` continua sem ler o disco.
4. `python/aifw/discovery.py`: o mapa entra em `GENERATED`.
5. Skills: a entrevista fica descrita só em `references/intake-impasse.md`; `/aifw` aponta para ela nos dois caminhos. `SKILL.md` ganha a leitura do mapa e a regra do projeto novo; `mudancas.md`, a atualização do mapa e os pontos adiados.
6. Docs: `project-intake.md`, `existing-project-adoption.md`, `HOW_TO_USE.md`, `migrations.md`, CHANGELOG, ADR-0091 (0089 e 0090 estão reservados por outras mudanças) e referência da CLI, se mudar.

## Decisions

- Documento em texto e não campos novos no Charter: as áreas pedem frases e listas, e campos no Charter reabririam a aprovação a cada ajuste.
- Lista de seções fixa: "não se aplica" é resposta válida; seção vazia não é.
- Regra de não começar código nas skills e não no hook: o hook é proteção contra engano, e uma trava nele barraria preparação legítima e exigiria mudança L3.

Alternativas descartadas: ampliar o Charter (rígido e reaprovação constante); só melhorar o texto da entrevista (nada avisaria quando o mapa falta).

## Risks and rollback

- Todo projeto com intake completo volta a incompleto até ter o mapa. É aviso no início da sessão; não bloqueia comando.
- A regra do projeto novo depende de o agente segui-la.
- Um projeto que já tenha `docs/project-blueprint.md` com outro uso sai `invalid`; `migrations.md` avisa.
- Rollback: reverter o commit do squash. Os mapas escritos ficam como documentos comuns.
