# Proposal — Graphify só com o projeto, e cópia e README sem o que é só do aifw

## Intent

Pedido da pessoa em 2026-12-27: o graphify "deve mapear apenas os arquivos dos projetos onde vamos trabalhar, e do aifw apenas as documentações, readmes e coisas que tenham realmente a ver com o projeto". Na simulação de adoção, 3 de 158 nós eram código ou testes do projeto.

## Scope

- `aifw claude enable` mantém no `.graphifyignore` as exclusões da ferramenta. Ficam no grafo o Charter, as specs aceitas, o `PROJECT_MAP.md`, `docs/`, `contracts/` e tudo o que é do projeto, inclusive skills e subagentes que não são do aifw.
- README e HOW_TO_USE: sem profiles que não existem, uso em outro projeto antes do desenvolvimento do próprio aifw, e `aifw claude enable` no caminho manual.
- Skill, subagentes e instruções do Claude Projects: sem o texto que só vale no repositório do aifw.

## Non-goals

- Mudar o que o graphify faz fora do `.graphifyignore`, ou o aviso de `--no-graphify`.
- Reescrever a skill ou retirar todas as citações de ADR dela.

## Acceptance

1. Num projeto adotado, o grafo não tem nó de `aifw.yaml`, `.aifw/` (salvo Charter e specs aceitas), `.claude/settings*.json`, skill `aifw-workflow` nem subagentes `aifw-*`.
2. Linhas da pessoa no `.graphifyignore` ficam; repetir o `enable` não muda o arquivo; um grafo antigo é refeito uma vez.
3. Arquivo ilegível ou não gravável não faz o `enable` falhar.
4. O README não cita profile que não existe em `profiles/`.
5. As cópias não citam caminho de código do aifw nem passo exclusivo do repositório dele, e a regra de segurança sobre hook e permissões continua valendo no próprio aifw.
