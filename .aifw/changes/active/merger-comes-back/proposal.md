# Proposal — Merger volta sozinho ao PR

## Intent

Depois de um conflito resolvido ou de uma recusa corrigida, a issue volta ao Merger e inicia nova revisão, sem ciclo; L3 CRITICAL e dúvida de nível ficam com o usuário (PRAC-41).

## Scope

- Passo 8 do agente Craude na Multica, com cópia versionada em `docs/merger.md`.
- Passo 4 do Merger em `docs/merger.md` (e na Multica).
- `references/multica.md` da skill `aifw-workflow`: devolver a issue ao Merger depois de corrigir uma recusa.
- Spec `project-work-rules`, ADR-0085, CHANGELOG e testes de texto.

## Non-goals

- Wakeup novo do Merger por CI: rodaria o Opus a cada CI terminada, inclusive a primeira e as vermelhas.
- Mudar quem decide L3 CRITICAL ou o que o Merger confere.

## Acceptance

- Com a issue já atribuída ao Merger, os comandos do Craude iniciam uma nova execução do Merger.
- Com a issue atribuída ao usuário, o Craude não a passa ao Merger.
- A skill manda devolver a issue ao Merger depois da correção de uma recusa e parar na terceira recusa.
