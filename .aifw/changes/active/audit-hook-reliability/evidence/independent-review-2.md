# Revisão independente, rodada 2 — audit-hook-reliability

Diff revisado: `105f0ac..46d5e63` (correção da rodada 1). Os dois revisores rodaram em paralelo, no fallback com `model: opus` (Neon indisponível desde a rodada 1), e devolveram a seção na resposta; a sessão orquestradora as transcreveu aqui.

## Adversário

Modelo: Claude (fallback); conversation_id: n/a

Escopo: `specs.py` (`CARD_LABEL`, `HOLDING`, `approving`), `hooks.py` (`control_target`, ramo do shell), os dois deltas de spec, CHANGELOG, `docs/claude-code.md`, ADR-0074, comentário em `claude.py` e os testes `test_chat_approval.py` e `test_false_blocks.py` (100 passed). Sonda Python sobre a HEAD num projeto temporário.

- Achado 1 da rodada 1 (rótulo do card com condição): corrigido. Não aprovam "Sim, aprovar, mas", "Sim, aprovar, porem espera", "Sim, aprovar, NÃO", "sim, aprovar nao", "Sim, aprovar, cancelado", "Sim, aprovar?" e "Sim, aprovarei depois"; os cinco casos de `LABEL_HOLDS` derrubam o pedido. Continuam aprovando "Sim, aprovar", "sim aprovar", "SIM, APROVAR", "Sim, aprovar!" e "Sim, aprovar a mudança big como está". Sem regressão contra a main no rótulo.
- Achado 2 da rodada 1 (nomes soltos no shell): corrigido. Passam `echo x > docs/approval.md`, `cp a.md docs/approval.md`, `sed -i s/a/b/ src/billing/change.yaml`. Continuam negados a escrita com cwd na pasta da mudança, `../approval.md` a partir de `evidence`, `Set-Location ...; Set-Content approval.md x`, `.AIFW/.../APPROVAL.md`, `appr*.md` na pasta da mudança e `*/*/*/*/approval.md` a partir da raiz. O resto do núcleo fixo não mudou.

Ressalvas (sem prova contra a spec):

- R5. Rótulo seguido de pedido extra sem palavra de espera ainda aprova ("Sim, aprovar e reescreve o auth", "Sim, aprovar, aguarde"); a main fazia o mesmo.
- R6. `cd "$DIR" && echo x > approval.md` não chega a `.aifw/` no texto e deixa de ser negado; a main negava. É o que o statement novo define.

Sem achado provado.

## Security

Modelo: Claude (fallback); conversation_id: n/a

Escopo: o mesmo diff e os achados da rodada 1. Achado 1 da rodada 1 corrigido. Nenhuma outra brecha além da abaixo.

### Achado 1 (baixa): comando recursivo que cita o nome solto volta a escrever no `change.yaml` e no `approval.md` das mudanças

- Onde: `python/aifw/hooks.py:358-361`. `reach` só é verdadeiro quando o texto do comando contém ".aifw" ou a pasta atual tem um componente `.aifw`; fora disso `controls` deixa `change.yaml` e `approval.md` de fora. O laço de padrões só olha palavras com glob.
- Categoria: autorização / núcleo fixo do hook (REQ-HOOK-CONTROL-NAMES, T-001).
- Cenário: na raiz do projeto, `find . -name change.yaml -exec sed -i 's/.../.../' {} +` ou `grep -rl status --include=change.yaml . | xargs sed -i ...` descem em `.aifw/changes/` e reescrevem o `change.yaml` (ou apagam o `approval.md`) de toda mudança. O texto não contém ".aifw", então nada nega.
- Evidência pelo caminho do dado: `find -exec` conta como escrita (`shell.py`), o trecho entra em `writing_text`, o texto contém `change.yaml`, mas o nome não está em `controls`. Em `105f0ac` e na main esses comandos eram negados: regressão. Não reproduzido por execução (a sonda foi negada pelo hook instalado).
- Correção sugerida: liberar o nome solto só quando vem depois de uma pasta que não é `.aifw` (`docs/approval.md`); sem pasta antes, continua contando.

### Ressalvas

1. "Sim, aprovar, só adiciona mais uma coisa", "Sim, aprovar sem a etapa 3" e "Sim, aprovar e também reescreve o módulo X" aprovam; a main também aprovava.
2. `cd` numa chamada e `echo x > approval.md` na seguinte só são negados se o Claude Code atualizar o `cwd` do payload. Não verificado.
3. `**/change.yaml` não é expandido e deixou de ser pego pelo nome solto; sem `dotglob` o padrão não entra em `.aifw`.
4. O hook instalado negou uma sonda só de leitura do revisor; ele é mais antigo que o código revisado.

Resultado: reprovado
