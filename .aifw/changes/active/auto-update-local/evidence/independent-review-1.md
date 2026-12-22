# Revisão independente: auto-update-local

## Security

Rodada 1. Modelo: Claude Opus (fallback; o Gemini ficou sem resposta em duas tentativas do `agy`: uma estourou 300 s, a outra teve a permissão `command` negada no modo plano).

Lidos por inteiro: script, testes, spec, proposta, design, tasks, evidências, ADR-0081, CHANGELOG, a seção nova de `docs/claude-code.md` e o código do hook que o diff toca sem alterar. O script, o `-Install`, o uv e a tarefa agendada não foram executados.

Nenhum achado provado. Conferidos sem brecha: injeção, privilégio da tarefa, origem HTTPS fixa, bloqueio do PreToolUse se o executável sumir durante a troca, preservação das alterações locais, segredos no log.

Ressalvas:

1. O agente pode rodar o `-Install` sem confirmação: o hook não vê o `uv` dentro do script (limite aceito no ADR-0025).
2. `-Install` rodado de uma worktree fixa a tarefa numa pasta temporária; apagada a pasta, a atualização para sem aviso.
3. A cópia da tarefa vem da pasta de trabalho, então uma edição local do script pode virar o código da tarefa.
4. As dependências do PyPI seguem faixas de versão e não passam pela `main`.
5. Sessões de projetos fora da pasta do aifw não contam como ativas, e o executável do hook é compartilhado.

## Adversário

Modelo: Claude (fallback); conversation_id: nenhum (o `agy` não respondeu em duas tentativas).

Rodada 1, eixo Spec. Lidos: script, testes, spec, proposta, design, tasks, evidências, ADR-0081, CHANGELOG, a seção de `docs/claude-code.md` e `python/aifw/claude.py` (o que o `enable` grava). Os cenários rodaram no Windows PowerShell 5.1 com repositórios git temporários e dublês de `uv`, `aifw`, `msg` e dos cmdlets de tarefa agendada; nada foi instalado nem registrado de verdade.

### Achado 1: o merge apaga sem aviso um arquivo local ignorado pelo git (severidade média)

- Local: `scripts/update-local.ps1:73`, `git merge --ff-only origin/main`.
- Spec: REQ-LOCAL-UPDATE-PRESERVE, "nunca deve trocar a branch da pasta principal nem descartar alterações locais".
- Cenário: `notas.md` está no `.gitignore` e existe na pasta principal com "anotacoes locais"; o commit novo tira a linha do `.gitignore` e passa a versionar `notas.md`.
- Resultado reproduzido: saída 0, `notas.md` passa a ter "do repositorio", o texto local se perde, o commit é marcado como aplicado e não há aviso. O padrão do `git merge` é sobrescrever arquivos ignorados. O mesmo arquivo sem a linha no `.gitignore` é preservado (saída 1, um aviso).
- Correção conferida: com `--no-overwrite-ignore` o merge sai com 1 e o arquivo fica intacto. Falta um teste desse caso.
- Alcance: exige um commit que versione um caminho antes ignorado, o que é raro.

### Achado 2: pasta principal com colchetes no caminho não vê a sessão ativa (severidade baixa)

- Local: `scripts/update-local.ps1:63-64`, `Get-ChildItem (Join-Path ...)` sem `-LiteralPath`; os colchetes viram curinga e o `-ErrorAction SilentlyContinue` esconde a falha.
- Spec: REQ-LOCAL-UPDATE, "com sessão ativa, não deve mudar nada".
- Cenário: pasta principal `proj [x]`, commit novo e `.aifw/runs/s.jsonl` gravado há 1 minuto.
- Resultado reproduzido: o `uv tool upgrade` é chamado, a pasta avança e o commit é marcado como aplicado. O esperado era adiar.
- Alcance: o caminho atual da pasta do aifw não tem colchetes.

### Conferido sem quebra

- A linha exata da tarefa (`conhost.exe --headless powershell.exe ... -File "..." -Root "..."`), lançada de `System32`, funciona com espaço e com acento no caminho, e o `conhost` espera o script terminar.
- Commit novo que chega durante o `uv`: a rodada seguinte o aplica.
- `enable` que falha duas vezes: um aviso só, commit não marcado, e a rodada seguinte completa.
- Arquivo local não rastreado e não ignorado que o commit também cria: preservado.
- `git`, `uv`, `aifw` e `msg` estão no PATH desta máquina; o remoto é HTTPS.

### Ressalvas

1. `-Install -Root .` ou `-Root "C:\pasta\"` (barra no fim) diz que registrou, mas a tarefa nunca funciona. Reproduzido: o `git fetch` sai com 128 em toda rodada, só no log, sem aviso. O comando documentado não passa `-Root`, por isso não reprova; resolver o caminho com `Resolve-Path` e tirar a barra final evitaria o caso.
2. O próprio `enable` altera arquivos versionados (`.claude/settings.json`, `.gitignore`), e a pasta principal já está assim hoje. Reproduzido com um arquivo comum: quando um commit traz a mesma alteração, o merge recusa mesmo com conteúdo idêntico e a atualização para até alguém limpar a pasta à mão. É o comportamento de SCN-LOCAL-UPDATE-DIRTY e a limpeza está nos non-goals, mas pode se repetir. Os commits pendentes hoje não tocam esses arquivos.
3. O `conhost` devolve 0 mesmo quando o script termina com erro (medido com `exit 7`), então o Agendador mostra sucesso sempre; a falha só aparece no log e no `msg`.
4. O `update.log` cresce sem limite, com pelo menos duas linhas a cada 10 minutos.
5. O commit é gravado em `notified` antes de o `msg` rodar, e o resultado do `msg` é ignorado: se ele falhar, a pessoa não é avisada daquele commit.
6. Não verificado: tarefa registrada de verdade, `git+https` real, `msg.exe` real a partir da tarefa e `aifw-hook.exe` em execução durante o upgrade.

Resultado: reprovado
