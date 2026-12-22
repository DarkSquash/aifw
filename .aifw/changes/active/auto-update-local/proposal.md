# Proposal — Atualização automática do aifw no PC

## Intent

Acabar com os três comandos que a pessoa roda à mão na pasta do aifw depois de cada merge (`git pull`, `uv tool install --force .`, `aifw claude enable`), PRAC-36.

## Scope

- `scripts/update-local.ps1`: atualiza o aifw instalado, a pasta principal e as cópias em `.claude/`; com `-Install`, troca a origem da instalação para a `main` do GitHub e registra a tarefa agendada do usuário.
- Testes do script, documentação em `docs/claude-code.md`, ADR-0081 e CHANGELOG.

## Non-goals

- Mudar o hook, a skill, as permissões ou as regras de confirmação de instalação.
- Atualizar outros projetos com AIFW no PC ou as worktrees já abertas.
- Corrigir as alterações locais já existentes na pasta principal (`.claude/settings.json`, `.gitignore`).
- Suporte a Linux e macOS.

## Acceptance

1. Com a `main` do GitHub nova e as sessões paradas, uma execução atualiza a instalação, avança a pasta principal e roda o `enable`.
2. Sem commit novo, a execução termina sem instalar nada.
3. Com registro de sessão gravado há menos de 15 minutos na pasta principal ou numa worktree, nada muda e a próxima execução tenta de novo.
4. Com a pasta principal em outra branch, a branch e os arquivos dela ficam iguais; só a instalação é atualizada.
5. Com alteração local que conflita com o pull, a alteração fica intacta e a pessoa é avisada.
6. Uma falha do uv não marca o commit como aplicado; a próxima execução tenta de novo e a pessoa é avisada uma vez por commit.
