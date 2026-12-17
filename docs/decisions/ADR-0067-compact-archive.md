# ADR-0067: Arquivo de changes compacto

- Status: accepted
- Date: 2026-12-17
- Impact: L2
- Change: `compact-archive`

## Contexto

`aifw spec archive` copiava a pasta inteira da mudança (proposta, design, tarefas, rastreabilidade, deltas e evidências) para `.aifw/changes/archive/`. As 37 pastas do arquivo somavam 607 arquivos e cerca de 34,7 mil linhas, que só crescem. Só `aifw spec list` lê o arquivo, e só o `change.yaml` (id, título, nível, estado). O restante já existe no histórico do git e no PR que fez a mudança.

## Decisão

1. `aifw spec archive` grava no arquivo só o `change.yaml` da mudança; as specs correntes continuam sendo instaladas como antes.
2. As changes já arquivadas foram podadas para o `change.yaml` (569 arquivos e cerca de 34,2 mil linhas a menos).
3. O contexto completo (proposta, design, evidências) fica no histórico do git e no PR.

## Alternativas descartadas

- Índice separado das changes arquivadas: um segundo artefato para manter em sincronia, sem leitor que precise dele além do `spec list`.
- Manter tudo no arquivo: custo crescente em repositório, buscas e contexto de agentes, sem leitor para esse conteúdo.

## Consequências

- Rastreabilidades e evidências de changes antigas só estão no git (`git log -- <pasta>` ou `git show <commit>:<caminho>`).
- Referências a arquivos de uma change já arquivada deixam de resolver no disco. O grep de aceitação (nomes de arquivos podados, em caminhos absolutos e relativos) achou quatro ADRs que citavam checkpoint e revisões; elas agora apontam para `git show f780ace:<caminho>`.
- Substitui, quanto ao conteúdo arquivado, o ponto "Arquivos arquivados não são reescritos" da ADR-0010: o arquivo guarda só o `change.yaml`; o contexto completo fica no git.

## Rollback

Reverter o commit restaura os arquivos podados; `archive_change` volta a copiar a pasta inteira ao reverter a mudança de código.
