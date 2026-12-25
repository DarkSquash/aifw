# Revisão independente, rodada 2

Condensado das seções devolvidas pelos dois revisores.

## Security (rodada 2)

Sem achado provado. O achado 1 e as ressalvas de `ENV=` antes do `make` e de redirecionamento estão fechados. Ressalvas: `--` não encerra a leitura de opções e `">"` entre aspas conta como redirecionamento, casos artificiais; `make > $(date +%F)_deploy.log build` pede a mais.

## Adversário (rodada 2)

A2, A3 e A4 corrigidos; A1 em parte.

- **R2-1 (baixa):** o resto da palavra depois de uma substituição de comando sem aspas conta como alvo. `make test > $(pwd)/deploy.log`, `make -C $(git rev-parse --show-toplevel)/deploy test` e `make OUT=$(pwd)/publish test` pedem; `make build > logs/$(date +%F)/publish.log` é negado em projeto `confidential`. Correção sugerida: palavra que começa com `/` não é alvo.

Resultado: reprovado
