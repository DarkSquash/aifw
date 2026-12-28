# ADR-0103: O graphify mapeia o projeto, não os arquivos do AIFW

- Status: accepted
- Date: 2026-12-27
- Impact: L1
- Change: `graphify-scope`
- Altera: [ADR-0045](ADR-0045-graphify-default.md)

## Contexto

A pessoa pediu que o graphify mapeie o projeto em que se trabalha e, do AIFW, só o que tem a ver com ele. Numa simulação de adoção, 3 de 158 nós eram código ou testes do projeto; a maioria vinha dos arquivos da ferramenta.

## Decisão

1. O `enable` acrescenta ao `.graphifyignore` da raiz as linhas que faltam: `.aifw/*`, `!.aifw/charter.yaml`, `!.aifw/specs/`, `aifw.yaml`, `.claude/settings*.json`, `.claude/skills/aifw-workflow/` e `.claude/agents/aifw-*.md`. Como a última regra que casa vence, depois de uma exclusão acrescentada as negações são escritas de novo.
2. Com grafo existente e linhas novas, roda `graphify update . --force` uma vez: sem `--force`, o graphify mantém os nós dos arquivos agora ignorados.
3. Falha ao ler ou gravar o `.graphifyignore` vira uma nota na linha `graphify`.
4. Charter, specs aceitas, `PROJECT_MAP.md`, `docs/`, `contracts/`, skills e subagentes que não são do AIFW continuam no grafo.

## Consequências

- O `.graphifyignore` é um arquivo novo para versionar; quem já habilitou roda o `enable` de novo.
- Uma linha do AIFW apagada volta no próximo `enable`.
- As negações acrescentadas valem sobre uma linha anterior da pessoa que exclua só o Charter ou só as specs; para excluí-los, escreva a linha dela depois das do AIFW.
- O grafo só é refeito quando o `enable` acrescenta linhas. Se elas já vieram pelo git, os nós antigos saem com `graphify update . --force`.
- Uma linha da pessoa que exclua a pasta `.aifw/` inteira continua valendo, e o Charter e as specs ficam fora.
- O `disable` não tira as linhas.

## Reversão

Reverter o commit, apagar as linhas do `.graphifyignore` e rodar `graphify update .`.
