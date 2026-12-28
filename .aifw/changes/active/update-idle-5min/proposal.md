# Proposal — Atualização automática espera 5 minutos e segue sempre a main do GitHub

## Intent

O usuário pediu em 2026-12-28 que a espera sem sessão ativa caia de 15 para 5 minutos. No mesmo dia apareceu um defeito: com o aifw reinstalado da pasta local, `uv tool upgrade aifw-cli` responde "Nothing to upgrade" e o script marca o commit como aplicado. O PC ficou com o pacote antigo de 26 a 28/12.

## Scope

- `scripts/update-local.ps1`: 5 minutos; `uv tool install --upgrade <origem do GitHub>` no lugar de `uv tool upgrade aifw-cli`.
- Um `aifw` instalado em execução também adia: uma suíte no `aifw validate` passa de 5 minutos sem gravar registro, e trocar o pacote no meio dela falharia e avisaria a pessoa à toa.
- Testes, `docs/claude-code.md`, ADR-0081 e CHANGELOG.

## Non-goals

- Mudar o intervalo de 10 minutos da tarefa agendada.

## Acceptance

1. Com um registro de sessão de 3 minutos, o script não atualiza; com um de 7, atualiza.
2. Com o `aifw` instalado em execução, não atualiza nem avisa falha.
3. O uv recebe sempre a origem do GitHub.
