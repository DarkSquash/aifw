# Proposal — Atrasos da revisão: Gemini, espera do QA e commit com escrita

## Intent

A medição da PRAC-27 mostrou que a revisão caiu para 22 a 27 min por mudança, não para 12 a 14, e achou três atrasos. Esta mudança (PRAC-29) corrige os três.

## Causas, com evidência

- **Gemini.** As 12 chamadas feitas desde o PR 54 falharam. Nas 10 com permissão negada, o transcript do `agy` mostra que o pacote citava a spec como `specs/*.delta.yaml`; o Gemini rodou `Get-ChildItem` para descobrir os nomes, o modo plano negou e a execução terminou sem resposta. Nas outras 2, ele estourou os 300 s. Com o mesmo diff (117 KB), caminhos exatos e a regra de não rodar comando, nenhuma de 6 execuções teve permissão negada; as 4 com limite de 300 s estouraram e as 2 com limite de 900 s terminaram em 328 e 329 s.
- **QA.** Ele espera com `sleep` fixo de 100 a 170 s. Na etapa 3 rodou a suíte avulsa e o `validate` porque o brief pediu a suíte.
- **Commit com escrita.** O hook pede confirmação e a sessão para até a pessoa responder. Em 20/12, dois comandos assim ficaram 290 e 138 min parados.

## Scope

1. `aifw-security` e `aifw-adversary`: o pacote lista cada arquivo com caminho absoluto exato, sem padrão nem pasta, e proíbe comando, subagente e web; limite de 600 s; espera em laços de até 165 s que também terminam quando o processo sai; nova tentativa só para resposta vazia, não para tempo esgotado.
2. `aifw-qa`: espera o `validate` com o mesmo laço, sem `sleep` fixo, e não roda a suíte avulsa quando o gate `tests` a cobre, mesmo que o brief peça.
3. Skill `aifw-workflow`: o brief do `aifw-qa` não pede a suíte; o brief dos invólucros traz o caminho exato de cada arquivo.
4. Hook: com `commits: allow`, commit na mesma linha de escrita local passa de `ask` para `deny`, com o motivo dizendo para rodar o commit em chamada própria. Com `commits: ask` continua pedindo.
5. Specs, ADR-0078, docs e CHANGELOG.

## Non-goals

- Trocar o modelo ou o esforço do Gemini, ou liberar comandos para ele.
- Mudar o que conta como escrita ao lado de um commit.
- Tirar o `validate --write` final da sessão principal.

## Acceptance

- A1: os templates `aifw-security` e `aifw-adversary` mandam listar caminhos exatos e trazem a proibição de comando, subagente e web no pacote.
- A2: o comando do `agy` nos dois templates usa `timeout 600`, o laço de espera cabe em 180 s por chamada e termina com o envelope ou com a saída do processo, e tempo esgotado não gera nova tentativa.
- A3: o template `aifw-qa` traz o laço de espera e proíbe `sleep` fixo e a suíte avulsa quando o gate `tests` a cobre; a skill proíbe pedir a suíte no brief.
- A4: com `commits: allow`, `echo x > f && git commit -m x` é negado com a orientação de separar; `git add -A && git commit -m x && git push` segue sem pedir; com `commits: ask`, o primeiro pede.
- A5: o Gemini real, pelo invólucro novo, devolve uma revisão desta mudança sem permissão negada.
- A6: suíte completa, ruff e gates passam.
