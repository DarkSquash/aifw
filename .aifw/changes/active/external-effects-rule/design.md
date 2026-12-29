# Design — Regras do core seguem a política de permissões do projeto

## Context

`permissions.yaml` já é a política que o hook aplica. O core exigia, além dela, a allowlist e uma aprovação por ação.

## Approach

O core passa a reconhecer a política de permissões como autorização permanente, e diz o que a política padrão não libera: apagar dados em banco remoto, force push sem lease, apagar branch remota, mudar a branch padrão e deploy de produção.

No hook, a detecção de `DROP`/`TRUNCATE` volta a olhar o texto de qualquer comando, menos citação conhecida, em vez de uma lista de programas de banco.

## Decisions

- ADR-0111 registra a mudança da Constitution; o ADR-0108 aponta para ele.
- A mudança entra no PR 103, que passa a L3. O merge é da pessoa.

## Risks and rollback

- Uma publicação feita por engano não volta atrás.
- O agente pode editar `.aifw/permissions.yaml` sem confirmação (ADR-0056). A edição aparece no diff, e o classificador a marca como L3.
- Rollback: reverter o PR restaura as regras e as perguntas.
