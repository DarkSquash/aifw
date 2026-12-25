# Proposal: O hook só pede o que importa

## Intent

A pessoa quer confirmar só o que for muito importante. Nas transcrições, 241 confirmações foram respondidas desde 10/12; reavaliadas com o hook atual, 57 ainda pediriam. Simulando esta mudança, sobram 7.

## Scope

- Nome de rede em código Python ou JavaScript não pede (com `opaqueCode: allow`).
- Escrita HTTP em localhost não pede.
- Instalar pacote, programa ou projeto (`npm install`, `uv tool install`, `uvx`, `git clone`) não pede, em todos os projetos; `installs: ask` no `permissions.yaml` restaura o pedido.
- `git push --force-with-lease` para branch de trabalho não pede.
- Commit na mesma linha de outros comandos não pede nem é negado (com `commits: allow`).
- Excluir arquivos do AIFW não pede. Só pede excluir a pasta raiz do projeto, uma que a contenha ou as pastas `.aifw` e `.claude` inteiras, do projeto ou da home.
- O que um executor de pacote (`npx`, `uvx`, `npm exec`, `pnpm dlx` e afins) roda é julgado como o comando direto.

Instalação e exclusão entraram a pedido da pessoa em mensagens de 24/12 (21:27 e 21:50 UTC), antes do "sim" de 21:51 UTC; o `summary` do `change.yaml` é o do plano inicial.

## Non-goals

- Interpretar o código embutido (tentativa reprovada, ADR-0083).
- Mudar as confirmações do modo automático do Claude Code.
- Mudar push na branch padrão, force push puro, exclusão de branch remota, merge, publicação, segredos ou aprovações.

## Acceptance

- Os cenários do delta passam em teste.
- Na comparação em lote com a main, só ficam mais livres os casos do Scope.
