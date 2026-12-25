# ADR-0093: Proteções do hook

- Status: accepted
- Date: 2026-12-25
- Impact: L2
- Change: `hook-protections`, PRAC-59
- Altera: ADR-0037, ADR-0072, ADR-0084 e ADR-0090 (`wrangler deploy --dry-run`)

## Contexto

A auditoria PRAC-50 (itens 2, 5, 6, 7 e 8) achou cinco pontos em que o hook deixava passar o que a documentação diz que ele pede ou nega: o push era julgado pela branch de antes da linha; faltavam arquivos de credenciais; um token podia ser mostrado na tela; vários deploys não eram reconhecidos; uma barra no fim de um comentário escondia a linha seguinte. A documentação também não dizia que `externalServices.writes: denied` não alcança MCP.

## Decisão

- O push é julgado na pasta (`cd`, `git -C`) e na branch (`checkout`, `switch`) em que vai rodar. Uma troca só vale sozinha para um push ligado a ela por uma corrente só de `&&`, no mesmo nível e que não venha depois de `||`, `|` ou `!`; fora disso o push é julgado em todos os lugares por onde a linha passou, inclusive o inicial. Subshell fechada devolve a pasta, e um bloco é julgado pelos lugares de quando aparece. Sem saber a pasta ou a branch, só roda com destino explícito de branch de trabalho.
- São negados `.netrc`, `_netrc`, `.pypirc`, `.git-credentials`, `.aws/credentials`, `.claude/.credentials.json`, `.docker/config.json` e o `.npmrc` dado por `~`, `$HOME`, `%USERPROFILE%` ou caminho absoluto fora do projeto. O gate de segredos do `aifw validate` continua com a lista de antes.
- É negado mostrar na tela (também dentro de texto ou substituição que o próprio comando imprime) variável terminada em `API_KEY`, `ACCESS_KEY`, `SECRET_KEY`, `PRIVATE_KEY`, `TOKEN`, `SECRET`, `PASSWORD` ou `PASSWD`.
- Uma tabela lista o que muda produção em Wrangler, Railway, Supabase remoto, Prisma, AWS, Azure, Heroku, EAS, Pulumi, CDK e Serverless; a leitura e a forma local ou simulada que a tabela traz (Wrangler, Supabase, AWS e Serverless) não pedem.
- A junção de linhas é uma só e não junta depois de um comentário do bash.
- MCP fica fora do hook: o controle é `mcpServers.deny` e `mcpServers.ask`.
- Com a sessão na branch padrão, o push ligado por `&&` a uma troca para branch ou pasta de trabalho deixa de pedir, porque o hook olhava a branch errada.

## Riscos aceitos

- Uma branch com o nome de um arquivo pode ser lida como troca de branch; o push é julgado por ela.
- Uma variável com nome de segredo que não é segredo deixa de ser mostrada; `${X:+sim}` confere se ela existe.

## Limites conhecidos

- `(git push origin main)`, `(npm publish)` ou `(vercel --prod)` entre parênteses não são reconhecidos; já era assim antes. `(cd x && git push)` sem destino pede, porque o `)` é lido como nome do remoto.
- `gh pr checkout`, e um `checkout` dentro de um bloco ou de `bash -c` com o push fora dele, não são acompanhados.
- Push em script ou `package.json` de outra pasta (`npm --prefix`) é julgado pela pasta da linha.
- No bash, só variável em maiúsculas conta.
- A tabela de deploys não cobre toda ferramenta nem toda operação; `sls`, apelido do Serverless, ficou fora porque no PowerShell é o `Select-String`.
- `git worktree add <pasta> -b y && cd <pasta> && git push -u origin HEAD` pede: a pasta ainda não existe quando o hook lê a linha.
- Um `.npmrc` relativo é negado só depois de um `cd` na mesma linha para `~`, `$HOME` ou caminho absoluto fora do projeto, o que inclui outro worktree fora da raiz; `cd ..` ou a sessão já aberta fora não são vistos.
- A leitura de aspas na tela segue um shell por comando: PowerShell quando há `$env:` ou um cmdlet, bash nos outros. Uma linha de PowerShell sem nenhum dos dois é lida como bash. Um bloco de PowerShell redirecionado para arquivo conta como mostrado.
- Na tela, nenhuma expressão composta é vista, solta ou dentro de `$( )` (`"Key: " + $env:X`, `"{0}" -f $env:X`, `$env:X + ""`, `@($env:X) -join ''`, `[string]::Concat(...)`), porque a mesma forma serve para checar se a variável existe (`"tem chave: " + [bool]$env:X`); variável intermediária (`$k = $env:X; $k`) e `Get-ChildItem env:` por nome indireto também não são vistas.
- Também passam `Write-Host len=$env:X.Length` sem aspas, `cd ~ && { cat .npmrc; }` e `bash -c "echo \"$GH_TOKEN\""`; `Write-Host (-not [string]::IsNullOrEmpty($env:X))` e `Write-Host ([bool]$env:X)` são negados embora não mostrem o valor.
- A simulação de um deploy nas demais ferramentas (`kubectl apply --dry-run=client`, `helm upgrade --dry-run`, `firebase deploy --dry-run`, `az ... --what-if`) pede; nas que o hook já conhecia, como antes.
- Os grupos `repos`, `boards`, `devops` e `pipelines` do `az` não pedem, nem nas exclusões.
- `(git checkout x); ...` e outros comandos colados a um `)` com separador passaram a ser lidos; os que ficam inteiros entre parênteses seguem não reconhecidos.
- Um `);` entre um caminho do Windows terminado em `\"` e outra aspa dupla na mesma linha (`(cd "C:\x\"); git push origin "main"`) não separa os comandos, como antes desta mudança. `grep ); .env`, com o `)` solto e sem aspas, que é erro de sintaxe no shell, deixa de ser negado.

## Alternativa descartada

Pedir confirmação em toda chamada MCP: o hook não distingue leitura de escrita, e isso contraria a decisão do ADR-0090 de só pedir o que importa.

## Reversão

`git revert` do commit de squash, `uv tool install --force .` e `aifw claude enable`. Nenhum dado é migrado.
