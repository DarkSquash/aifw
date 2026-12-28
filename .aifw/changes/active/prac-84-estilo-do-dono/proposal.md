# Proposta — Estilo de código do dono nos projetos do aifw

Os agentes do aifw passam a escrever código no estilo do dono (nomes e organização tirados de um app Flutter do dono, sem o que ele faz de ruim), por uma skill instalada pelo `aifw claude install` e exigida pela tabela de skills ao editar código.

## Critérios de aceitação

- A skill `my-style` existe com regras de qualquer linguagem (identificadores em inglês, comentários em português) e uma seção do que não copiar com motivo.
- Não há trecho, nome de tabela, banco ou dado de negócio do app no repositório.
- `aifw claude install` instala a skill; o teste prova.
- A tabela do template e a do dono exigem a skill ao editar código.
