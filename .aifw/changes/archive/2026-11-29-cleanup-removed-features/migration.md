# Migration — Limpar referências a recursos removidos

Não há migração de dados, formato ou código: a mudança só altera texto normativo e specs aceitas.

## Passos para a pessoa

1. Depois da aprovação formal e da edição do Charter, rodar `aifw intake approve` no terminal: a troca de "conformance evals" por "avaliação de roteamento" reabre o Charter.
2. Nada a fazer em projetos que usam o AIFW: a Constituição do framework não é copiada para eles (`templates/constitution.md` só estende e não cita waiver nem break-glass).

## Compatibilidade

- Nenhum comando, schema ou arquivo persistido muda.
- Waiver e break-glass já não existiam no código desde o ADR-0047; o texto passa a dizer o que o hook faz.

## Rollback

Reverter o commit. O Charter volta ao texto anterior e precisa ser reaprovado com `aifw intake approve`.
