# Sonda: `uv tool upgrade aifw-cli` no Windows (TASK-PROBE)

Data: 2026-12-22. uv 0.12.7, Windows 11, CPython 3.14.7.

## Isolamento

- Em toda chamada: `UV_TOOL_DIR` e `UV_TOOL_BIN_DIR` apontando para pastas novas em `...\scratchpad\probe\tools` e `...\probe\bin`, conferidas com `uv tool dir` / `uv tool dir --bin`. Sem `--python-preference`, sem `update-shell`, PATH intocado.
- Origem git de teste: clone do repo em `...\probe\origem`, branch `main` resetada para `1ecf96f` (HEAD da worktree); versao do pacote sempre `0.5.0`. Instalada com `uv tool install "git+file:///.../origem@main"` (sem negativa do hook).
- Executaveis reais (`~\.local\bin\aifw.exe`, `aifw-hook.exe`) antes e depois: iguais, 2026-12-20 13:44:12, SHA-256 `B3636059...CEC29` (aifw) e `73B07134...9DEDE` (aifw-hook). Nao tocados.
- Observacao: o primeiro `git commit` na origem tentou assinar com gpg (pinentry abriu e expirou); depois `commit.gpgsign=false` so no repo de teste.

## (a) Versao nao muda, so o commit

| Passo | Resultado |
|---|---|
| `uv tool upgrade aifw-cli` apos commit novo | exit 0, ~9 s. Atualiza o repo, reconstroi, "Reinstalled aifw-cli v0.5.0", troca `- ...@antigo` por `+ ...@novo`. `direct_url.json` traz o commit novo; `site-packages\aifw\__init__.py` ganhou a linha do commit. |
| Mesmo comando sem commit novo | exit 0, ~1,1 a 1,2 s, "Nothing to upgrade" (duas vezes). |

Conclusao (a): funciona. uv compara o commit resolvido do branch, nao a versao. Custo sem novidade: ~1 s.

## (b) Processo vivo durante a atualizacao

Travas usadas (todas por PID, encerradas no fim):

1. `Scripts\python.exe` do ambiente isolado rodando `import aifw; sleep` (real: o python.exe do venv fica vivo como processo pai + o python base filho).
2. Lancadores `Scripts\aifw-hook.exe` e `bin\aifw-hook.exe`: NAO foram executados (o hook do projeto nega rodar `aifw-hook`; nenhum comando de `aifw.exe` fica bloqueado lendo stdin). Foram emulados por um processo pwsh que abriu os dois arquivos com `FileShare.Read` (bloqueia escrita/remocao como um exe em execucao). Limite: nao e um exe rodando de verdade.

| Condicao | Comando | Resultado |
|---|---|---|
| `python.exe` do venv em execucao | `uv tool upgrade aifw-cli` (2 vezes) | exit 0. Atualiza normalmente; o upgrade nao remove o `python.exe` do venv, so os pacotes e os lancadores. |
| `aifw-hook.exe` (lancador) preso | `uv tool upgrade aifw-cli` | exit 1: `failed to remove file ...\Scripts/aifw-hook.exe: O arquivo ja esta sendo usado por outro processo. (os error 32)`. ~9 s (depois de baixar e construir). Instalacao ficou no commit antigo, intacta e funcional (`aifw --version` = 0.5.0, `aifw doctor` healthy, `uv tool list` ok). `direct_url.json` continuou com o commit antigo. |
| lancador preso (e python.exe vivo) | `uv tool install --force <origem>@main` | exit 2: `failed to remove directory ...\Scripts: O arquivo ja esta sendo usado (os error 32)`. **Instalacao QUEBRADA**: `Lib\site-packages` apagada, `Scripts` parcial, `aifw.exe` falha com `ModuleNotFoundError: No module named 'aifw'`, `uv tool list` diz "Failed find package". Os `.exe` em `bin` continuam existindo e quebrados. |
| so `python.exe` do venv vivo | `uv tool install --force` | exit 2: `failed to remove directory ...\Scripts: Acesso negado (os error 5)`, de novo instalacao quebrada (mesmo estado). Confirma que `--force` apaga o ambiente inteiro e nao tolera nenhum processo vivo do venv. |
| nada vivo | `uv tool install --force <origem>@main` | exit 0, instalacao refeita e funcional. E a recuperacao da quebra acima. |

## Conclusao

- Comando para o script: `uv tool upgrade aifw-cli`. Nao usar `install --force` (pior caso: deixa a ferramenta quebrada se qualquer processo do venv estiver vivo).
- Falha tem raiz no lancador `aifw.exe`/`aifw-hook.exe` em uso: o upgrade sai com codigo 1 e a instalacao antiga permanece funcional. O script deve tratar exit != 0 como "atualizacao adiada", sem apagar nada, e tentar de novo depois.
- Recuperacao se alguem rodou `--force` e quebrou: encerrar os processos do venv e rodar `uv tool install --force "git+...@main"` de novo.
- Um `python.exe` do venv vivo (ex.: sessao rodando `python -m aifw`) nao impede o upgrade; so os lancadores `.exe` impedem.

## Nao verificado

- Lancador `aifw.exe`/`aifw-hook.exe` realmente em execucao (so emulado com handle sem compartilhamento de escrita). Um exe em execucao no Windows pode ser renomeado, o que o handle emulado tambem impede (comportamento de uv com exe rodando pode diferir: possivel sucesso se uv renomear em vez de apagar). Vale confirmar com um hook real em ambiente de teste.
- Origem `git+https` real (aqui foi `file://`); tempo de rede nao medido.
- Interacao com o hook do Claude Code em uso real (varios hooks simultaneos por sessao).

## (c) Troca de origem na primeira vez, de diretorio para git (TASK-SCRIPT, 2026-12-22)

Isolamento igual ao acima (`UV_TOOL_DIR`/`UV_TOOL_BIN_DIR` em `...\scratchpad\probe2`, mesma origem git de teste). Executaveis reais antes e depois: SHA-256 `B3636059...CEC29`, iguais.

| Passo | Resultado |
|---|---|
| `uv tool install <diretorio>` | exit 0; receipt com `directory = ...`. |
| `uv tool install "git+file:///...origem@main"` **sem `--force`** | exit 0. So troca o pacote (`- aifw-cli from file:///...` / `+ aifw-cli from git+file:///...@<commit>`); o venv nao e recriado. Receipt passa a `git = "file:///...origem?rev=main"`; `direct_url.json` com `vcs_info` e o commit. `aifw --version` 0.5.0, `aifw doctor` healthy. |
| commit novo na origem, depois `uv tool upgrade aifw-cli` | exit 0; "Updated ... (c3cde5a)", `-` commit antigo `+` commit novo; `direct_url.json` com o commit novo. Passa a seguir a main. |
| Repetir a troca com o `python.exe` do venv vivo (launcher + python base filho, `import aifw; sleep`) | exit 0, sem erro; instalacao funcional (`aifw --version`, `aifw doctor` healthy). Diferente do `--force` (secao acima), que quebra nesse caso. |
| Rodar de novo o mesmo `uv tool install git+...@main` | exit 0, "Checked 7 packages", nada muda (idempotente). |

Conclusao: o `-Install` usa `uv tool install "git+https://github.com/DarkSquash/aifw@main"` sem `--force`; nao precisa checar processo vivo nem sessao. Se um lancador (`aifw-hook.exe`) estiver em uso, o comando pode falhar como o upgrade, sem apagar o ambiente (nao medido para a troca de origem; so o upgrade foi medido com lancador preso).

Nao verificado: troca de origem com lancador `.exe` preso; `git+https` real.
