# Revisão independente, rodada 1

Condensado das seções devolvidas pelos dois revisores (Gemini 4 Neon).

## Security

- **Achado 1 (baixa):** `make_goal_kind` devolve um tipo só. Em projeto `confidential` ou `restricted`, `make deploy publish` pede em vez de negar.
- Ressalvas: `ENV=prod make deploy` cai só em código opaco e, com `opaqueCode: allow`, roda sem pedir; `make dockerPush` não pede, embora a spec diga "no nome"; destino de redirecionamento conta como alvo; `make` agora é escrita desconhecida, que um revisor pode rodar; `make -- -C deploy` é artificial. Sem achado na troca de `indirect.requests`, em `files_run` e na retirada de `assess verdict`.

## Adversário

- **A1 (média):** destino de redirecionamento conta como alvo. `make test > deploy.log` pede e, em projeto `confidential`, `make build > publish.log` é negado.
- **A2 (baixa):** o mesmo do achado 1 do security.
- **A3 (baixa):** opções agrupadas ou abreviadas vazam o valor como alvo: `make -sC deploy test`, `make -kf deploy.mk test`, `make --dir deploy test`.
- **A4 (baixa, texto):** a spec diz "no nome", o código exige palavra isolada para `release`, `push`, `upload` e `destroy`.
- Ressalvas: `make SHELL=./run.sh` e `--eval` deixam de ser vistos e o ADR-0094 não cita; valor de `-E` e `--eval` separado conta como alvo.

Resultado: reprovado
