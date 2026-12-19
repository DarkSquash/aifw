# Proposal — Confiabilidade do hook e da aprovação (auditoria geral, etapa 1)

## Intent

A auditoria geral de 2026-12-18 (PRAC-21) provou falhas que desligam a proteção em silêncio, gravam aprovação que a pessoa não deu ou bloqueiam trabalho legítimo. Esta mudança corrige as que ficam no caminho de toda sessão: saída do hook, logs, regra do Stop, aprovação pelo chat, veredito do avaliador, gate de revisão e falsos bloqueios.

Os achados têm id (`hooks-1`, `sec-1`...). O detalhe de cada um (evidência, cenário reproduzido, correção sugerida) está no relatório da auditoria e nos arquivos `<fatia>.json` que o orquestrador passa a quem executa.

## Scope

1. Chamadas do git num só helper, em UTF-8 e com listas separadas por NUL (win-3, win-4, win-5, specs-5, assess-8 na parte do acento).
2. Saída do hook em UTF-8 e falha de handler que não vira "hook não instalado" (hooks-2, win-1, win-2, cli-4, win-9).
3. Logs JSONL com escrita travada e leitura que pula linha ruim (hooks-3, win-6, win-7, assess-3, assess-12).
4. Regra do Stop: vê código commitado depois dos testes, não perde a baseline no compact, funciona com `aifw.yaml` em subpasta, aguenta arquivo ilegível (hooks-1, hooks-4, hooks-5, hooks-7).
5. Aprovação pelo chat: só a resposta inteira de aprovação aprova; id entre aspas é reconhecido; aprovar pelo terminal descongela a sessão; Stop não cobra testes enquanto o plano espera resposta (sec-1, specs-1, hooks-9, hooks-11).
6. Gate `independent-review`: ignora linha de exemplo e reprova com qualquer `reprovado` (specs-2).
7. Avaliador: veredito da sessão não desce com mensagem seguinte nem some com falha passageira; falha rápida em erro permanente; recurso sombra não derruba comando real; texto que sai da máquina passa por um `redact` que cobre o que o `secrets scan` detecta (assess-1, assess-2, assess-6, assess-7, assess-9, sec-2).
8. Falsos bloqueios: núcleo fixo casado por caminho inteiro; leitura de arquivo de controle não é negada; a regra de aprovação casa a chamada, não a palavra; mensagem própria para chamada direta do hook (hooks-8, sec-8, sec-9, specs-9, cli-6).
9. Ferramenta `Monitor` passa pelas regras de shell (sec-10).
10. Modelo que o ranking não conhece (Fable) não é negado como "abaixo da cascata"; textos trocam "Opus" por "agente principal" (hooks-10, assess-5).
11. ADR-0074, CHANGELOG, docs e skill alinhados ao que mudou.

## Non-goals

- Bugs da CLI, specs, adoção e contexto fora do caminho do hook (etapa 2).
- Cortes de recursos: assinatura de commit, resolvedor de política, recursos sombra, `evals/`, gate do PROJECT_MAP (etapa 3, cada corte com a decisão da pessoa).
- Dividir `hooks.py`, mover assets para o pacote, comandos novos (`claude disable`, `hook explain`) (etapa 4).
- Endurecimento contra agente malicioso (ADR-0034, ADR-0037): nenhuma lista de nomes nova.

## Acceptance

- A1. No Windows, sem `PYTHONUTF8` nem `PYTHONIOENCODING`, a saída do `aifw-hook` para um motivo com acento e para um comando com `→` é UTF-8 válido e o processo sai com 0.
- A2. Exceção num handler: PreToolUse devolve `ask` com o erro; os outros eventos não devolvem nada e gravam `HookError` no log da sessão.
- A3. Oito processos gravando 200 linhas cada no mesmo log: 1600 linhas lidas, nenhuma corrompida. Uma linha truncada no log não impede o Stop de bloquear nem quebra `aifw runs show` e o avaliador.
- A4. Editar e commitar código depois do último teste verde: o Stop bloqueia. Um SessionStart com `source: compact` na mesma sessão não zera a baseline. Projeto em subpasta do repositório git: o Stop vê a edição.
- A5. "ok, cancela isso", "sim, mas espera", "ok. na verdade não" não aprovam e derrubam o pedido; "sim", "sim!", "pode seguir", "show, pode fazer", "Sim, aprovar ..." aprovam. Os casos já cobertos pelos testes continuam iguais.
- A6. `aifw spec request-approval "id"` congela a sessão como sem aspas; `aifw spec approve` no terminal apaga o pedido pendente e a sessão descongela.
- A7. `independent-review.md` com um exemplo `Resultado: aprovado` dentro de bloco de código e a linha real `Resultado: reprovado`: o gate falha.
- A8. Sessão com veredito L3 CRITICAL e mensagem seguinte avaliada como L1 FAST: o veredito gravado continua L3 CRITICAL e o contexto diz que foi mantido. Avaliador indisponível não apaga veredito gravado. `aifw change assess` explícito troca o veredito.
- A9. Erro 401 ou 404 do serviço do avaliador não é repetido; a espera total de um pedido não passa de 10 s.
- A10. Todo padrão que `secrets.PATTERNS` detecta é apagado por `redact`, e o texto dos quatro recursos do avaliador passa por ele antes de sair.
- A11. `ls .aifw/runs 2>/dev/null | head`, `cat docs/approval.md`, editar `exchange.yaml`, `aifw spec approve --help`, `command -v aifw-hook` e `git check-ignore x` não são negados. `aifw spec approve <id>` no shell do agente e escrita em `.aifw/changes/<id>/approval.md` continuam negados.
- A12. `Monitor` com `command` que faz push para a branch padrão pede confirmação como no Bash; `aifw claude check` acusa settings com o matcher antigo.
- A13. Delegar com `model: fable` em L3 CRITICAL passa; os textos de `assessment.py`, do hook e da skill não dizem mais que o agente principal é Opus.
- A14. Nomes de arquivo e `user.name` com acento: a aprovação grava o nome certo, e o digest de validação, o `secrets scan` e os sinais do diff enxergam o arquivo.
- A15. Suíte inteira verde em Windows e Linux; `ruff check` e `ruff format --check` limpos; `aifw validate --change audit-hook-reliability --write` sem bloqueio.
