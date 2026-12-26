# Reavaliação das recusas gravadas

Feita em 2026-12-26 com o código da `main` (ea5c07e) e o desta mudança (depois das quatro rodadas de revisão), sobre 319 comandos de shell recusados nas sessões de 11 a 25/12. Os comandos não são copiados aqui, porque trazem caminhos e textos privados.

| Regra | main | mudança | Recusas novas |
| --- | --- | --- | --- |
| Arquivo protegido | 43 | 11 | 0 |
| Aprovação | 69 | 4 | 0 |
| Revisor (169 dos 182 comandos) | 169 | 12 | 0 |

## O que ainda é negado

- Arquivo protegido: 3 escritas reais (apagar `evidence/validation.json`; gravar `.claude/settings.json` em dois projetos de teste), 4 comandos que o hook não consegue ler e 4 enganos que ficam (`foreach` do PowerShell com o corpo na mesma linha, `python -c` com o nome numa atribuição da linha de comando, crases escapadas num padrão de busca, e uma pasta protegida passada a um script).
- Aprovação: 2 execuções diretas do hook e 2 de `claude -p`.
- Revisor: 4 instalações por `npx` ou script com commit, 3 `agy` fora do modo plano (`--version` e `--help`), 3 consultas lidas como ação remota ou git local, 1 `find -exec` e 1 escrita no arquivo de revisão pelo shell.

## Comparação com a main

3.051 textos: os literais dos testes e uma amostra de comandos reais, cada um avaliado como Bash.

| Regra | Ficou livre | Passou a negar |
| --- | --- | --- |
| Arquivo protegido | 11 | 7 |
| Aprovação | 13 | 0 |
| Revisor | 117 | 4 |

- Os 11 do arquivo protegido são leituras, cópias para fora e padrões de busca. Os 13 da aprovação citam as palavras ou importam o hook. Os 117 do revisor são escrita fora do projeto, `git fetch`, código Python ou JavaScript e texto que cita rede; os que apagam pasta da home seguem pedindo confirmação pela regra geral.
- Dos 7 que passaram a ser negados, 6 escrevem mesmo no núcleo (`cp x .claude/`, `D=.claude; f=$D/settings.json; echo x > "$f"`). O outro é um engano novo: o comando guardado numa variável (`$G ... $EX`) conta inteiro.
