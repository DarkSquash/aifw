# Proposal: Hook com menos bloqueios por engano em três regras

## Intent

O usuário achou o hook rígido demais. Nas sessões de 11 a 25/12 foram 340 bloqueios do hook, quase todos em três regras que negam pela menção, não pela ação. As três passam a negar só a ação real. O usuário escolheu a direção em 25/12, sem usar o decisor (PRAC-62).

## Scope

1. Arquivos protegidos: só o destino de uma escrita conta.
2. Aprovação: negar o comando direto e o código Python que chama uma função de aprovação; citar as palavras não conta.
3. Revisores: liberar arquivos temporários, `git fetch`, repositórios fora do projeto e código que só cita rede. Escrita legível no projeto, commit, push, instalação e serviço externo seguem negados.

## Non-goals

- O "sim" ao plano, a proteção de segredos e as confirmações de push na `main`, publicação, deploy e exclusão do projeto não mudam.
- Usar o decisor para julgar comandos.
- Comandos que o hook não consegue ler: seguem contando inteiros na regra 1 (4 dos 42 casos).
- Fechar contornos deliberados.

## Acceptance

- Os cenários novos e alterados dos três deltas passam como testes, e os testes de escrita real no núcleo fixo seguem passando.
- As recusas gravadas das três regras, reavaliadas com o código novo, são contadas antes e depois. Toda recusa que sobra e toda escrita real que passaria é lida e explicada em `evidence/replay.md`, sem copiar comandos com dados privados.
- Uma comparação com a `main` sobre os comandos dos testes lista tudo o que ficou mais livre, e cada item cai em uma das três regras.
- `python -m pytest` e `aifw validate` passam.
