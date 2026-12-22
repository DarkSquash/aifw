# Proposal — Skill aifw-workflow curta, com arquivos de apoio de leitura obrigatória

## Intent

O `SKILL.md` do `aifw-workflow` tem 26,6 mil caracteres. Depois de compactar a conversa, o Claude Code devolve só os primeiros 5.000 tokens de cada skill, então as regras do fim (revisão, limites do hook, impasse) somem sem aviso. A pessoa aprovou em 2026-12-22 a direção: uma skill curta, quatro arquivos de apoio e a leitura deles exigida pelo hook.

## Scope

- `SKILL.md` com no máximo 12.000 caracteres (meta: 10.000), com teste que falha acima disso.
- `references/revisao.md`, `references/mudancas.md`, `references/multica.md` e `references/intake-impasse.md`, com o texto que sai do `SKILL.md`.
- `aifw claude enable`, `check` e `disable` tratam os quatro arquivos como tratam o `SKILL.md`.
- O hook nega o passo cujo arquivo de apoio não foi lido por quem o executa, a sessão principal ou o subagente, e volta a exigir depois de compactar ou limpar a conversa.
- ADR-0079, docs e CHANGELOG.

## Non-goals

- Mudar regra do fluxo: o texto muda de lugar e perde repetição, nenhuma regra é criada, afrouxada ou removida.
- Exigir leitura do subagente que não executa nenhum desses passos: a definição dele já entra inteira quando ele é chamado.
- Provar que o agente entendeu ou seguiu a regra: o hook só sabe que o arquivo foi aberto.
- Exigir a leitura no intake e na adoção, configurar a trava no `permissions.yaml` ou cobrir PR aberto por outra via que não `gh pr create`.

## Acceptance

- O `SKILL.md` do template tem no máximo 12.000 caracteres e cita os quatro arquivos com o passo de cada um.
- Cada regra do `SKILL.md` anterior está no `SKILL.md` novo ou num arquivo de apoio, conferida em `evidence/rule-map.md`.
- Sem a leitura, o hook nega chamar um revisor, `aifw spec new|request-approval|archive`, `gh pr create` (só com `spec.multica`) e `aifw impasse open`, com o arquivo a ler no motivo; depois da leitura, deixa passar. A leitura vale só para quem a fez: a da sessão principal não libera o subagente, nem o contrário.
- Depois de `SessionStart` com `source` `compact` ou `clear`, volta a negar; com `resume`, não.
- `aifw claude enable` instala os quatro arquivos, `check` acusa o ausente e o diferente do template, e `disable` apaga os intactos e mantém os editados.
