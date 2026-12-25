# Revisão independente, rodada 3

Condensado da seção devolvida pelo adversário.

## Adversário (rodada 3)

R2-1 fechado nos casos registrados.

- **Achado 1 (baixa, regressão da última correção):** ignorar palavra começada por `/` esconde um alvo relativo com substituição no meio: `make dist/$(cat VERSION)/publish` e `make build/$(date +%F)/deploy` deixam de pedir.
- **Achado 2 (baixa, igual com e sem a correção):** o resto da palavra que não começa por `/` ainda conta como alvo: `make build > $(date +%F)_publish.log`, `make TAG=$(date +%F)_release build` e `mingw32-make build > $(Get-Location)\publish.log` pedem, e os de publicação são negados em projeto `confidential`.

Terceira reprovação: a revisão para e o caso vai à pessoa.

Resultado: reprovado
