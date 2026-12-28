# Design — Atualização automática espera 5 minutos e segue sempre a main do GitHub

## Context

`uv tool upgrade` segue a origem gravada. Reinstalado da pasta local, o pacote não mudava e o commit era marcado como aplicado.

## Approach

`uv tool install --upgrade <origem do GitHub>` troca a origem e atualiza no mesmo comando. A espera cai para 5 minutos, e um `aifw` instalado em execução também adia.

## Decisions

- O processo é reconhecido pelo caminho, porque a suíte roda dentro de um `aifw validate` de outro caminho.
- O intervalo de 10 minutos da tarefa não muda.

## Risks and rollback

Uma etapa de mais de 5 minutos sem registro e sem `aifw` em execução parece parada, e a troca acontece no meio dela; repetir a ação negada resolve. Rollback: reverter o PR.
