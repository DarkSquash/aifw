# Revisão independente — audit-cli-specs-adoption (rodada 2)

A rodada 1 reprovou com quatro achados provados e está em `evidence/independent-review-1.md`. As correções entraram no commit `eeb15af`. Nesta rodada, `aifw-security` e `aifw-adversary` revisaram em paralelo (ADR-0073) só o diff `76b45de..eeb15af` e os achados anteriores; devolveram a seção na resposta e o orquestrador transcreveu.

## Security

Modelo: Claude (fallback); conversation_id: n/a (o Neon estava indisponível: o `agy` devolveu `no output produced` em todas as tentativas).

Escopo: diff `76b45de..eeb15af` (`context.py` `require_relative` e `inside`, `claude.py` `hook_events`, `gates.py` `run_command`, `intake.py` `parse_charter_value` e os testes), o achado S1 da rodada 1, REQ-CONTEXT-LINKS e A15. Cenários rodados com o `.venv` do worktree (Python 3.14, Windows), interceptando `os.stat`, `os.lstat`, `os.readlink`, `os.scandir`, `os.listdir`, `ntpath.realpath` e `ntpath._getfinalpathname*` e anotando todo caminho que o `build_index` toca.

### S1 (rodada 1): corrigido

`inside()` chama `require_relative` antes do `resolve()`, com a mesma regra do `safe_path`. Foram testadas 13 formas em 4 lugares do documento (link inline, link de referência, `depends-on` e `sources`):

- Formas de rede (`\\host\share\x.md`, a forma com `%5C%5C`, `\/host/share/x.md`, `/\\host\share\x.md`, `\\?\UNC\host\...`, a forma codificada dela e `\\.\UNC\host\...`): todas dão `RESTRICTED_REFERENCE`, e nenhum caminho UNC chega a uma chamada ao sistema de arquivos.
- Formas com drive: em link, `C:\...`, `C:/...` e `C:x.md` são lidas como URL com scheme e descartadas sem acesso; em `depends-on` e `sources` dão `RESTRICTED_REFERENCE` sem acesso.
- Os 37 testes dos quatro arquivos alterados passam, entre eles `test_unc_link_is_rejected_before_touching_the_path`.

### Achados novos

Nenhum provado.

- `claude.py`: só aperta a validação do formato do `settings.json`, que falha com `POLICY_CONFLICT`.
- `gates.py`: o `except BaseException` mata a árvore de processos e repassa a exceção; nenhum caminho engole o erro.
- `intake.py`: o texto cru entra como item de lista, passa pelo schema e é gravado por `write_yaml`; não há injeção.

### Ressalvas (sem prova de exploração; não reprovam)

- Um caminho que começa com uma barra e não tem drive ainda passa por `require_relative` e é resolvido na raiz do drive local antes de ser rejeitado (link `/\pasta\x.md`; `/pasta/x` em `depends-on` ou `sources`). Há `stat` e `realpath` locais fora da raiz, sem leitura de conteúdo nem acesso de rede. O mesmo acontece no `safe_path` da `main` e no `../` que sai da raiz. Para fechar, basta recusar também um nome que comece com `/` em `require_relative`.
- As ressalvas da rodada 1 (`secrets.py` com CR sozinho, texto cru no achado, código sob `docs/`) não mudaram.

Não verificado: conexão SMB real (as chamadas ao sistema foram interceptadas); Linux e macOS; a suíte completa (só os quatro arquivos de teste alterados).

## Adversário

Modelo: Claude (fallback); conversation_id: n/a (o Neon estava fora: o `agy` devolveu `no output produced`).

Escopo: eixo Spec. Diff `76b45de..eeb15af` contra os três achados da rodada 1, REQ-AIFW-INTAKE-TEXT, REQ-HOOK-ENABLE-KEEP-USER, REQ-AIFW-GATE-TIMEOUT, REQ-CONTEXT-LINKS e os critérios A13 e A16. Cenários rodados numa pasta temporária com o `.venv` do worktree; os quatro arquivos de teste do diff deram 37 passed.

### Conferência dos achados da rodada 1

- **Achado 1 (`intake set` cortava o texto num campo de lista): corrigido.** `--field outcomes --value "Fechar a issue #123 em 1 hora"` grava o texto inteiro num item; `"Objetivo: reduzir o tempo"` também; uma lista YAML continua lista; o valor vazio é recusado pelo schema. Nenhum valor testado foi cortado sem aviso.
- **Achado 2 (`settings.json` com `hooks` nulo numa entrada): corrigido.** Com `{"hooks":{"Stop":[{"hooks":null}]}}`, com `hooks` texto e com `[null]`, `claude check` e `claude enable` saem com `POLICY_CONFLICT`, e o `doctor` termina o relatório com o erro no campo do Claude. Formas válidas continuam funcionando.
- **Achado 3 (Ctrl+C deixava o gate rodando): corrigido.** Com um gate que inicia um filho e um neto, um `KeyboardInterrupt` simulado dentro de `communicate()` chega a quem chamou, e o filho e o neto morrem.

### Regressões do diff desta rodada

Nenhuma com cenário que falha. O link UNC dá `RESTRICTED_REFERENCE` com o alvo; `/docs/b.md`, `docs\b.md` e `b.md` existentes não geram achado; `/missing.md` gera `BROKEN_REFERENCE`. O resultado do timeout não mudou.

Nenhum achado provado.

### Ressalvas (sem prova de regressão, não reprovam)

- Num campo de lista, um texto que não é YAML válido ainda falha com erro de YAML em vez de ser gravado como texto (`"Meta: tempo: 2h"`, `"* lojistas"`, `"[WIP] terminar"`). A `main` falha igual e o erro é explícito. REQ-AIFW-INTAKE-TEXT e A13 limitam a regra ao campo de texto.
- Num campo de lista, um texto entre aspas agora fica com as aspas.
- Um Ctrl+C durante o `communicate()` que vem depois do `kill_tree` no ramo de timeout não é tratado; sem efeito prático, porque a árvore já foi encerrada.

Não feito: suíte completa e Linux/macOS.

## Traços fracos apontados pelo `spec analyze`

Avisos, não bloqueios: SCN-AIFW-DISCOVERY-GIT (0,321) e SCN-CONTEXT-LINE-ENDINGS (0,397). Os testes ligados a eles são `tests_python/test_adoption.py` e `tests_python/test_context_links.py`.
