# Design — Estilo de código do dono nos projetos do aifw

## Context

O dono quer que o código que os agentes do aifw escrevem se pareça com o dele, para ler e mexer sem estranhar. A fonte é o app Flutter `app_revendedor` (218 arquivos Dart, só leitura). Ele pediu para não copiar o que é ruim. Do app entram só regras de estilo, com exemplos neutros: nenhum trecho, nome de tabela, banco ou dado de negócio vai para o repositório.

Hoje o aifw não tem lugar para o estilo do dono. O mecanismo que já faz agentes seguirem regras por tipo de arquivo é a tabela de skills (`skill-packs.yaml`, ADR-0100), lida pelo hook `aifw-skills`.

## Approach

- Skill nova `my-style` em `templates/claude/skills/my-style/`: um `SKILL.md` só, com as regras pessoais que valem para qualquer linguagem. Padrões que foram decisão daquele projeto (provider, módulos com bindings, sufixos EC/VN, extensão de tema, migrações) ficam de fora, a pedido do dono, e a arquitetura (camadas, pastas) também: cada projeto escolhe a mais indicada. Cada regra traz a forma certa; a seção "Fora do estilo" lista o que não copiar e o motivo.
- Escopo da skill: código novo e projetos sem padrão firmado. Projeto com padrão próprio (o próprio aifw em Python) segue o padrão que já tem; a skill não manda renomear nada.
- `aifw claude install` copia a skill para `~/.claude/skills/my-style/`, sobrescrevendo como faz com a skill `aifw` (a fonte é o repositório).
- Pacote exigido novo "Código" na tabela do template, para arquivos de código (`*.dart`, `*.py`, `*.ts`, `*.tsx`, `*.js`, `*.jsx`, `*.go`, `*.kt`, `*.java`, `*.cs`, `*.rs`). Como o aifw não sobrescreve a tabela do usuário, a mesma entrada é acrescentada à mão em `~/.claude/skill-packs.yaml` do dono, e o CHANGELOG avisa em "Atenção ao atualizar".
- ADR-0110 registra a decisão.

## Decisions

- Nomes (decisão do dono): arquivos, classes, funções e widgets sempre em inglês; comentários em português; o idioma do texto de tela fica aberto, caso a caso.
- Contrato + implementação deixa de ser regra: só com duas implementações ou troca no teste.
- Exigida, não sugerida: sugerida o agente pode pular, e o pedido é que os projetos sigam o estilo.

## Risks and rollback

- Custo: a skill é carregada uma vez por sessão que edita código; fica curta (menos de 80 linhas).
- Conflito com projeto que já tem estilo: a skill diz que o padrão do projeto vence.
- Rollback: tirar o pacote "Código" da tabela (ou `enabled: false` nele) desliga a exigência na hora; reverter o PR tira a skill do install.
