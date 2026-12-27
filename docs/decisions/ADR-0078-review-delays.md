# ADR-0078: Atrasos da revisão: Gemini, espera do QA e commit com escrita

- Status: accepted; a negação do commit na mesma linha de escrita saiu no [ADR-0090](ADR-0090-ask-only-what-matters.md); o limite e as repetições da espera do `agy` foram revistos pelo [ADR-0097](ADR-0097-agy-wait-20min.md)
- Date: 2026-12-22
- Impact: L2
- Change: `review-delays`, PRAC-29

## Contexto

A medição da PRAC-27 mostrou a revisão em 22 a 27 min por mudança, não em 12 a 14, e achou três atrasos:

- As 12 chamadas ao Gemini desde o PR 54 falharam. Em 10, o pacote citava a spec como `specs/*.delta.yaml`; o Gemini rodou `Get-ChildItem` para descobrir os nomes, o modo plano negou e a execução terminou sem resposta. As outras 2 estouraram os 300 s. Com o mesmo diff (117 KB), caminhos exatos e a regra de não rodar comando, nenhuma de 6 execuções teve permissão negada; as 4 com limite de 300 s estouraram e as 2 com limite de 900 s terminaram em 328 e 329 s.
- O `aifw-qa` esperava com `sleep` fixo de 100 a 170 s e, na etapa 3, rodou a suíte avulsa e o `validate` porque o brief pediu a suíte.
- O commit na mesma linha de escrita local fazia o hook pedir confirmação e a sessão parava até a pessoa responder. Em 20/12, dois comandos assim ficaram 290 e 138 min parados.

## Decisão

1. Revê a espera do [ADR-0073](ADR-0073-parallel-review-round.md). `aifw-security` e `aifw-adversary` listam no pacote cada arquivo com caminho absoluto exato (descoberto com Glob, sem padrão nem pasta) e levam o bloco "Regras de leitura": só ler arquivo e buscar texto, sem comando, subagente nem web, no máximo 10 arquivos extras. O `agy` roda com `timeout 600`; a espera é um laço de até 165 s por chamada (`timeout: 175000`) que termina com `"status"` ou `exited with code`, repetido até 4 vezes. Só `no output produced` ou resposta vazia ganha uma nova tentativa; tempo esgotado (código 124) vai direto para "Neon indisponível".
2. O `aifw-qa` espera o `aifw validate --change` com o mesmo laço, sem `sleep` fixo, e não roda a suíte avulsa quando o gate `tests` a cobre, mesmo que o brief peça. A skill `aifw-workflow` manda o brief dos invólucros trazer o caminho exato de cada arquivo e não pedir a suíte ao `aifw-qa`.
3. Revê o item de commit misto do [ADR-0072](ADR-0072-fewer-permission-prompts.md). Com `commits: allow`, o commit na mesma linha de escrita local de arquivos (`filesystem-write`: redirecionamento, `rm`, programa desconhecido) ou de código que o hook não lê (`opaque`: script, `eval`) passa de `ask` para `deny`, com o motivo mandando rodar o `git commit` em chamada própria. Ao lado de leitura ou escrita externa fora das liberadas pelo ADR-0072 (`curl`, `gh api`, `ssh`, `scp`, `wget`, `gh pr checkout`, `gh release download`) ou de menção a segredo, continua `ask` com o texto de sempre; com `commits: ask` o commit sempre pede. O que conta como misto não muda.

## Consequências

- Quem confirmava à mão o commit ao lado de escrita local ou de script passa a ver uma negação e refaz em duas chamadas. Os demais commits mistos seguem pedindo. Nada que antes pedia passa a rodar sem pergunta.
- Uma revisão que estoura 600 s custa 10 min antes do fallback, contra até 10 min das duas tentativas de 300 s de antes.
- O texto dos três subagentes e da skill mudou: rode `aifw claude enable` depois de atualizar.

## Reversão

Reverter o commit e rodar `aifw claude enable`.
