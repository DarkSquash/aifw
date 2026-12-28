# ADR-0110: Estilo de código do dono como skill exigida

- Status: accepted
- Date: 2026-12-28
- Impact: L2
- Change: `prac-84-estilo-do-dono`
- Amends: ADR-0100 (tabela do template ganha um pacote exigido e o install passa a copiar uma skill)

## Contexto

O dono quer ler e mexer no código que os agentes do aifw escrevem como se fosse dele. Não havia lugar para o estilo pessoal. O que já faz agentes seguirem regras por tipo de arquivo é a tabela de skills (ADR-0100).

## Decisão

- Skill `my-style` (`templates/claude/skills/my-style/SKILL.md`), só com regras de nomes e organização que valem em qualquer linguagem; arquitetura e pastas ficam abertas por projeto.
- `aifw claude install` a copia para `~/.claude/skills/my-style/`, sobrescrevendo como a skill `aifw`: a fonte é o repositório.
- Pacote exigido "Código" na tabela do template, para os arquivos de código. A tabela já existente do usuário não é alterada.
- Vale para código novo e projeto sem padrão firmado; o padrão do projeto vence.

## Alternativas recusadas

- `CLAUDE.md` global: carregado em toda sessão, com ou sem código, e não é distribuído pelo aifw.
- Pacote sugerido: o agente pode pular, e o pedido é que os projetos sigam o estilo.
- Regras no `AGENTS.md` de cada projeto: uma cópia por projeto, que diverge.

## Consequências

- Uma carga da skill (menos de 80 linhas) por agente que edita código.
- Quem já tem `~/.claude/skill-packs.yaml` copia o pacote à mão.
- Edições na cópia instalada da skill são perdidas no próximo install.

## Reversão

Tirar o pacote "Código" da tabela desliga a exigência na hora (`enabled: false` desliga a tabela inteira); reverter o PR tira a skill do install.
