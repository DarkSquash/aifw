# Proposal — Pedir confirmação só para excluir e instalar

## Intent

A pessoa quer que o hook só pare o trabalho para pedir confirmação quando o agente exclui arquivos ou instala algo. Hoje ele também pede para arquivos de controle (inclusive em comandos só de leitura no PowerShell), para editar fora dos paths do plano, para commitar com arquivo de controle alterado e para ler serviços fora da allowlist.

## Scope

- `python/aifw/hooks.py`: arquivos de controle deixam de pedir; o núcleo fixo (`HARD_CONTROL`) passa a negar sem perguntar; `changeScope` passa a `allow` por padrão; commit com arquivo de controle alterado não pede; leitura externa fora da allowlist não pede (salvo dados confidential/restricted); exclusão pede só quando o alvo é arquivo do AIFW (`aifw.yaml`, `.aifw/`, skill e subagentes do AIFW), e excluir outros arquivos do projeto deixa de pedir; enquanto o plano espera o "sim", as ferramentas de falar com a pessoa continuam livres.
- `python/aifw/shell.py`: excluir qualquer arquivo (`rm`, `Remove-Item`, `del`, `git rm`, `rmdir`) é exclusão, recursiva ou não, e o hook compara os alvos com os arquivos do AIFW; cmdlets e literais de leitura do PowerShell (`Select-Object`, `Select-String`, `Format-*`, `Out-String`, `Measure-Object`, `Sort-Object`, `Where-Object`, string solta) são leitura.
- Schema e scaffold de `permissions`, testes, ADR-0056, docs/claude-code.md, skill (template e cópia), CHANGELOG.

## Non-goals

- Continuam pedindo, por serem raros e irreversíveis fora da máquina: push na branch padrão, force push, tags, merge de PR, publicar pacote, deploy de produção, escrita em serviço fora da allowlist, delegação para sessão na nuvem, assinar commit, arquivo de segredos citado.
- Não muda o modo de permissão do Claude Code nem as settings do usuário.

## Acceptance

- SCN-HOOK-ASK-DELETE-INSTALL, SCN-HOOK-QUIET-CONTROL, SCN-HOOK-HARD-CORE-DENY, SCN-HOOK-PS-READS e SCN-HOOK-REPLY-WHILE-WAITING passam.
- Suíte inteira, ruff e gates verdes.
