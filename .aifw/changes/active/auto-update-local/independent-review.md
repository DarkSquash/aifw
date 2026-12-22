# Revisão independente: auto-update-local

## Security

Aprovada sem achado provado na rodada 1, ver `evidence/independent-review-1.md`; as ressalvas 2 e 3 foram corrigidas (`scripts/update-local.ps1:35` recusa worktree e `:99` só renova a cópia se o script for igual ao da `origin/main`).

## Adversário

Modelo: Claude (fallback); conversation_id: nenhum (o `agy` não respondeu na rodada 1).

Rodada 2, eixo Spec, só a diferença desde a rodada 1 (`evidence/independent-review-1.md`): `--no-overwrite-ignore`, `-LiteralPath`, `$Root` absoluto sem barra final, testes novos e textos do ADR-0081, do design e de `docs/claude-code.md`. Os cenários rodaram no Windows PowerShell 5.1 com repositórios temporários e dublês; nada foi instalado nem registrado de verdade.

Nenhum achado provado.

### Achados da rodada 1

1. Arquivo local ignorado apagado pelo merge: fechado. No mesmo cenário, duas execuções saem com 1, o texto local fica intacto, o commit não é marcado e há um aviso só. Com o arquivo tirado do caminho, a rodada seguinte completa.
2. Sessão ativa não vista com colchetes no caminho: fechado. Com a pasta `proj [x]` e a worktree `w [1]` com registro de 1 minuto, o `uv` não é chamado e nada muda. Com o registro antigo, a rodada atualiza, avança, roda o `enable` na pasta certa e marca o commit.

### Regressões procuradas

- Arquivos ignorados ao lado dos versionados (`__pycache__`, `*.log`, `.claude/agents/`) não fazem o merge recusar, nem quando o commit apaga a pasta versionada; os arquivos locais ficam.
- `-Install` com `-Root .`, com barra no fim e com barras `/` registra o caminho absoluto limpo. A linha registrada, lançada de `System32` pelo `conhost`, aplica o commit. Isso fecha a ressalva 1 da rodada 1.
- Os textos do ADR, do design e dos docs trazem o comando de merge novo, e o ADR explica a recusa.

### Ressalvas

1. `GetFullPath` usa a pasta em que o PowerShell foi aberto, não a do `cd`. Numa sessão aberta em outra pasta, `-Install -Root .` depois do `cd` é recusado com "has no .git folder", sem instalar nem registrar. Só registraria a pasta errada se a pasta inicial também fosse um repositório. O comando documentado não passa `-Root`.
2. `-Root "C:\pasta\"` passado a `powershell -File` chega com uma aspa sobrando e o `GetFullPath` dá erro. Reproduzido na execução normal: o fetch falha, nada muda. A tarefa registrada não passa por isso, porque o caminho dela já está limpo.
3. Continuam as ressalvas 2 a 6 da rodada 1; a 2 (o `enable` altera arquivos versionados) agora está no ADR-0081.
