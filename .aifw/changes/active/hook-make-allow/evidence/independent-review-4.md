# Revisão independente, rodada 4

Condensado da seção devolvida pelo adversário, com escopo restrito à linha desfeita (commit 54b13b8).

## Adversário (rodada 4)

Achado 1 da rodada 3 fechado: `make dist/$(cat VERSION)/publish` e `make build/$(date +%F)/deploy` pedem.

- **Achado 1 (média, já existia na rodada 1):** o resto que começa por `-` depois de `$(...)` ou crases é lido como opção e o alvo some: `make $(cat ENV)-deploy`, `make docker-$(cat ARCH)-push` e `make dist-$(cat VERSION)-publish` rodam sem pedir. Contradiz o critério 2.
- **Achado 2 (baixa):** o mesmo resto pode ser lido como opção com valor e engolir o alvo seguinte: `make -C $(pwd)-demo deploy` e `make build-$(date +%F)-iso publish` rodam sem pedir.

Resultado: reprovado
