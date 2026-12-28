# Design — Graphify só com o projeto, e cópia e README sem o que é só do aifw

## Context

O `aifw claude enable` roda `graphify update .` na raiz e o grafo recebe os arquivos da ferramenta. O graphify lê o `.graphifyignore` com a sintaxe do gitignore, inclusive negação.

## Approach

`enable_graphify` acrescenta ao `.graphifyignore` as linhas que faltam, com o mesmo auxiliar que já cuida do `.gitignore`, e refaz com `--force` um grafo que já exista quando entram linhas. As cópias em `templates/claude/` perdem o texto que só vale no repositório do aifw; README e guia separam usar de desenvolver.

## Decisions

- ADR-0103, que altera o ADR-0045.
- O Charter e as specs aceitas ficam no grafo: são do projeto.
- O diff toca dois componentes (núcleo e skill), o que o `change classify --diff` marca como `cross-module`; por isso a revisão segue a cascata do nível CRITICAL, mesmo com o impacto da mudança em L1.

## Risks and rollback

- Risco: uma regra copiada que os revisores usam perder força. Mitigação: a regra de hook e permissões ficou genérica, sem caminho.
- Rollback: reverter o PR, apagar as linhas do AIFW no `.graphifyignore` e rodar `graphify update . --force`.
