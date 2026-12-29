# ADR-0056: Pedir confirmação só para excluir arquivos do AIFW e instalar

- Status: aceita; excluir arquivo do AIFW e instalar deixaram de pedir pelo [ADR-0090](ADR-0090-ask-only-what-matters.md); `--force-with-lease` em branch de trabalho também deixou de pedir pelo [ADR-0090](ADR-0090-ask-only-what-matters.md); as opções `changeScope` e `opaqueCode` saíram pelo [ADR-0105](ADR-0105-drop-opaque-and-scope-options.md); excluir a raiz do projeto, `.aifw` ou `.claude` passou a ser negado; escrita fora da allowlist roda com `externalServices.writes: allowlist`, pelo [ADR-0108](ADR-0108-hook-allows-or-denies.md)
- Data: 2026-12-02
- Altera: ADR-0037, ADR-0039, ADR-0054

## Contexto

Mesmo depois do ADR-0054, a pessoa continuava vendo confirmações que não quer: arquivos de controle (inclusive em comandos só de leitura no PowerShell, onde um literal de string e `Select-Object` eram tratados como escrita), edição fora dos `paths` do plano aprovado (`changeScope`, ADR-0039), commit com arquivo de controle alterado (ADR-0037) e leitura de serviço fora da allowlist. Por outro lado, `rm arquivo` simples nem era exclusão para o hook, e `rm -rf build` pedia.

## Decisão

1. Só o núcleo fixo `HARD_CONTROL` (`.git/`, `.husky/`, `change.yaml`, `approval.md`, `.aifw/runs/`, `.aifw/impasses/`, `.claude/settings*`, `evidence/validation.json`) conta como controle, e é negado sem perguntar: a pessoa edita esses arquivos, o agente usa o CLI. Os demais arquivos de controle (`aifw.yaml`, Charter, permissões, gates, specs aceitas, skill e subagentes do AIFW, `.venv/`, `node_modules/`) deixam de gerar achado. `protectedPaths` da política continuam pedindo.
2. O commit com arquivo de controle alterado não pede. Continuam pedindo o commit misto, o assinado e `commits != allow`.
3. `changeScope` passa a `allow` por padrão; `ask` continua opcional e restaura a confirmação fora dos `paths` e na ampliação dos `paths` do `tasks.yaml`.
4. Leitura externa fora da allowlist não pede, salvo dados `confidential` ou `restricted`, que negam. Escrita externa fora da allowlist continua pedindo.
5. Exclusão pede só quando atinge um arquivo do AIFW: `aifw.yaml`, qualquer coisa em `.aifw/`, `.claude/skills/aifw-*`, `.claude/agents/aifw-*`, ou uma pasta que contenha algum deles (`.`, `.claude`, a raiz do projeto e seus pais). Excluir `.claude/settings*` é negado, por ser núcleo fixo. Com `find -delete` e um filtro de nome (`-name`, `-iname`, `-path`, `-ipath`, `-regex`, `-iregex`, `-wholename`; `-type`, `-maxdepth`, `-mtime` e afins não são filtro), o ponto de partida só conta quando ele mesmo é arquivo do AIFW; `cd` antes do comando e `~`, `..`, `/` entram na conta; `git rm --cached` não exclui. Vale para `rm`, `Remove-Item` e seus apelidos, `git rm` e `find -delete`, recursivos ou não. Um alvo com glob ou variável pede só se o texto citar um desses caminhos. O `destructive` do analisador continua marcando toda exclusão e os comandos destrutivos do git (`reset --hard`, `clean -f`, `branch -D`, `checkout --`), de modo que um impasse aberto com `stopDestructiveChanges` segue congelando-os; só o achado de confirmação mudou. Force push, `DROP TABLE` e `dd` continuam pedindo.
6. No PowerShell, `Select-Object`, `Select-String`, `Format-*`, `Out-String`, `Measure-Object`, `Sort-Object`, `Where-Object`, `Write-Output`, `Write-Host`, `ConvertTo-Json`, `ConvertFrom-Json` e um literal de string entre aspas numa linha são leitura.
7. Com o plano esperando o "sim", passam as ferramentas que só falam com a pessoa (`mcp__hearthbot__*`, `AskUserQuestion`, `mcp__claude-code-remote__send_message`); as demais continuam negadas.

Continuam pedindo: instalação, push na branch padrão, force push, tags, merge, publicar, deploy de produção, escrita externa fora da allowlist, sessão na nuvem, assinatura, arquivo de segredos citado, MCP em `ask`. Aprovações continuam negadas ao agente.

## Consequências

- O agente pode alterar política, gates ou specs aceitas sem perguntar; o diff e o commit continuam revisáveis no PR.
- Excluir arquivos comuns do projeto, inclusive em lote, deixa de pedir; o git é a rede de segurança para o que está commitado.
- O hook deixa de proteger editar `.venv/` e `node_modules/` pelas ferramentas de edição.
- A mudança vale para todos os projetos (padrão do código).
- Um `mv` de arquivo do AIFW para fora não conta como exclusão.

## Rollback

Reverter a mudança; `changeScope: ask` restaura só a regra do escopo.
