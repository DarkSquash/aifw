# Design — Pedir confirmação só para excluir e instalar

## Context

Depois do PR 25, a pessoa ainda vê confirmações que não quer. Exemplo real: `git fetch; git status | Select-Object; gh pr view; Get-Content <arquivos de controle>; "---x"` pediu "changes the AIFW control file .claude/settings.json", porque o analisador trata a string solta e `Select-Object` como trechos que escrevem. Fontes de confirmação hoje (`item_findings`, `evaluate`): arquivo de controle, fora dos paths do plano (`changeScope`), commit com controle alterado, leitura externa fora da allowlist, exclusão recursiva/forçada, instalação, push protegido, merge, publicar, deploy, escrita externa, nuvem, assinatura, segredos. `rm arquivo` simples hoje não pede. Enquanto o plano espera o "sim", o hook nega todas as ferramentas, inclusive as de responder na thread.

## Approach

1. Arquivos de controle (`control_target`): só o núcleo fixo `HARD_CONTROL` conta, e conta como `deny` com o motivo "a pessoa edita este arquivo; o agente não"; os demais deixam de gerar achado. `planned_control` e a ampliação dos paths do `tasks.yaml` deixam de importar para o ask. `dirty_control` no commit deixa de pedir.
2. `changeScope` passa a `allow` por padrão (código e schema); `ask` continua disponível como opção.
3. Leitura externa fora da allowlist: sem achado, salvo `confidential`/`restricted` (continua `deny`). Escrita externa continua pedindo.
4. Exclusão: só pede quando o alvo é um arquivo do AIFW: `aifw.yaml`, qualquer coisa em `.aifw/`, a skill e os subagentes do AIFW em `.claude/` (`.claude/skills/aifw-*`, `.claude/agents/aifw-*`). Excluir `.claude/settings*` é negado, por ser núcleo fixo. Vale para `rm`, `Remove-Item`/`ri`/`del`/`erase`/`rmdir`/`rd`/`unlink`, `git rm` e `find -delete` (`mv` não conta como exclusão), recursivos ou não; um alvo que é pasta-mãe de um desses (`rm -rf .`, `rm -rf .claude`) também pede. Excluir qualquer outro arquivo do projeto não pede, inclusive `rm -rf build`, `git clean`, `git reset --hard`, `git branch -D` e `git checkout -- <arquivo>`. Alvo com glob ou variável só pede se o texto citar um desses caminhos. `find <início> -delete` trata o início como alvo inteiro, salvo quando há filtro de nome ou caminho (`-name`, `-iname`, `-path`, `-ipath`, `-regex`, `-iregex`): aí pede só se o início ou o filtro citar caminho do AIFW. `-type`, `-maxdepth` e afins não são filtro. A pasta efetiva segue `cd`, `pushd`, `Set-Location`/`sl` e `Push-Location` do mesmo comando.
5. PowerShell: `Select-Object`, `Select-String`, `Format-*`, `Out-String`, `Measure-Object`, `Sort-Object`, `Where-Object`, `Write-Output`, `Write-Host` e literal de string solto são leitura em `analyze`.
6. `pre_tool_use`: com o plano esperando o "sim", ferramentas que só falam com a pessoa (`mcp__hearthbot__*`, `AskUserQuestion`, `mcp__claude-code-remote__send_message`) passam; o resto continua negado.
7. Testes novos em `tests_python/test_hooks.py`; testes antigos que esperavam ask para controle, escopo ou leitura externa são ajustados ao novo contrato.

## Decisions

- Núcleo fixo vira `deny` em vez de `ask`: o agente nunca precisa editá-lo à mão (o CLI grava aprovações, registros e validação), e um `deny` não aparece para a pessoa.
- Ações remotas irreversíveis continuam pedindo: são raras e não dá para desfazer fora da máquina; o merge é sempre da pessoa (regra do projeto).
- A mudança vale para todos os projetos (padrão do código), não só para este.

## Risks and rollback

- Sem confirmação, o agente pode alterar política, gates ou specs aceitas por engano; o diff do PR e o commit continuam revisáveis.
- Exclusões de arquivos do projeto (inclusive recursivas, `git clean`, `git reset --hard`) deixam de pedir: a pessoa escolheu isso; o git e o PR seguem como rede de segurança para o que está commitado.
- Rollback: reverter o commit.
