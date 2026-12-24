# Design: O hook só pede o que importa

## Context

O regex `NETWORK` marca como escrita externa qualquer código que cite `socket` ou `requests`, mesmo em texto. Ler o código com `ast` foi reprovado duas vezes na segurança (ADR-0083). A regra do commit misto vinha da checagem de arquivo de controle no commit, que o ADR-0056 retirou.

## Approach

1. `shell.py`: o item de rede de `inline_script` ganha a marca `code`; `hooks.py` o aceita quando `opaqueCode` é `allow`, `writes` não é `denied` (com `human-approval` também passa) e os dados não são `confidential` nem `restricted`.
2. `hooks.py`: escrita externa em localhost passa nas mesmas condições de escrita e dados. O commit só pede quando `commits` não é `allow`; o cálculo de `mixed`, `beside_write` e `beside_commit` sai.
3. `hooks.py` e `permissions.schema.json`: chave opcional `installs` (`allow` por padrão, `ask` restaura), no molde de `changeScope`; `trustedPackages` só vale com `ask`. `shell.py`: `--force-with-lease` sem outro sinal de força marca a escrita destrutiva como `lease`, e `hooks.py` a ignora só com `remoteMutation: branches`, quando `protected_push` julga o destino, e nunca com `destructiveChanges: denied`. Desvio do plano inicial (tirar o item no `shell.py`): liberaria o push na branch padrão em projetos `autonomous`, fora do Scope.
   `shell.py`: o executor de pacote soma ao item `install` os itens de cada palavra que pode ser o comando interno.
4. `hooks.py`: `deletes_aifw` vira `deletes_root` e acha só a raiz do projeto, os pais dela e as pastas `.aifw` e `.claude` inteiras, do projeto ou da home (um alvo terminado em `/*` conta como a pasta); `AIFW_PARENTS`, `AIFW_FILE` e o uso de `AIFW_TEXT` nas exclusões e em `inline_script` saem. O núcleo fixo segue negado por `control_target`.
5. A skill `aifw-workflow` deixa de mandar pedir aprovação para instalar e para excluir arquivo do AIFW; `trustedPackages` sai do `permissions.yaml` deste repositório.

## Decisions

Um código que de fato envia dados pela rede passa a rodar sem confirmação do hook. É a troca consciente desta mudança: o hook não distingue citar de usar. O modo automático do Claude Code continua avaliando o comando.

## Risks and rollback

- Risco: excluir arquivo do AIFW ainda não commitado (uma pasta de plano ativo, por exemplo) não tem volta e deixa de pedir. O que está commitado volta pelo git.
- Risco: um pacote malicioso ou com nome errado roda código na instalação sem confirmação do hook. Decisão da pessoa em 24/12; `installs: ask` restaura por projeto.
- Risco: envio de dados por script sem confirmação do hook. Limite: ler segredos segue negado e projetos `confidential` ou `restricted` não mudam.
- Risco: `--force-with-lease` sobrescreve commits remotos da branch de trabalho. Limite: o git recusa se o remoto mudou desde o último fetch.
- Rollback: `git revert` do commit de squash e reinstalar com `uv tool install --force .`; nenhum dado é migrado.
