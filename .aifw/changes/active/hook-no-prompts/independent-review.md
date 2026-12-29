# Revisão independente — hook-no-prompts (L2 CRITICAL, PRAC-81)

O resumo de cada rodada está em `evidence/independent-review-1.md` a `independent-review-6.md`. Na quinta reprovação o caso foi à pessoa, que autorizou a conferência final (29/12/2026, 00:46 UTC) e aceitou que a lista de CLIs e verbos de envio de segredo é finita.

## Security

Modelo: gemini-4-neon-medium; conversation_id: c718b59b-b981-4e66-8352-7e317ea87d04 (rodada 5, a última dele)

Rodadas 1 a 5, com achados provados em todas e corrigidos: exclusão em banco remoto por `ssh`, `xargs`, contêiner, heredoc e HTTP; segredo enviado por `curl` e por CLIs de hospedagem, nuvem e cluster; bloqueios indevidos de chave de identidade, de `DELETE` local e de download de arquivo de segredo. O último achado (`gcloud compute scp .env vm:/srv/` rodava) fechou no 0929ab5; o fechamento foi conferido na conferência final.

## Adversário

Modelo: gemini-4-neon-medium; conversation_id: 94c64629-db34-42fa-a3ce-8750740b3bbb (conferência final, 0929ab5)

Rodadas 1 a 5, com achados provados corrigidos: os mesmos grupos acima, além de `gh release delete`, simulação de `rsync`, testes negados com impasse aberto e textos imprecisos. Na conferência final não houve achado provado, e o achado da rodada 5 fechou nos dois sentidos (enviar é negado, baixar roda).

## QA

Conferido até fe02bb0, base origin/main a466bd6. Não há `docs/project-blueprint.md`, então não há linha `Mapa:`.

### Verificação

- Na rodada anterior (0929ab5): testes ligados ao diff, 2.421 passaram, 0 falhas; `aifw validate --change hook-no-prompts`, sem `--write`, bloqueava só pela falta deste arquivo. A suíte inteira é do CI.
- Neste diff (0929ab5..fe02bb0): os quatro arquivos de teste tocados (`test_no_prompts.py`, `test_ask_only_what_matters.py`, `test_fewer_prompts.py`, `test_hook_protections.py`), 1.117 passaram, 0 falhas. Em `python/`, só comentários mudaram (`permissions.py`, `shell.py`).

### Critérios de aceitação

| Critério | Evidência |
|---|---|
| Itens 1 a 8 sem `ask` com a política de projeto novo | `tests_python/test_no_prompts.py` (`RUNS`, `DENIED`, `RULE_RUNS`, `RULE_DENIED`, impasse, nuvem, `make`, deploy) |
| Toda negação nova traz o próximo passo | `test_a_denial_says_the_next_step`; motivos de `protected_push` e `evaluate` lidos |
| Comparação com a `main` | `evidence/compare-main.md`, refeita no código atual: 19.371 comandos, nenhum `deny` para livre na sessão |
| Merger segue mergeando | o hook não age fora de projeto aifw, e o diff não muda isso |
| Item 9 e chaves opt-in | `test_opt_in_keys_still_ask`, `test_an_unreadable_policy_still_asks` |
| Ressalvas do PR 93 | docstrings em `hooks.py` e `hook_control.py`, linha no ADR-0105, `git config core.pager x` em `RUNS` |

### Rastreabilidade

Todo cenário dos dois deltas tem link para teste que existe, e nenhum cenário antigo foi perdido. `SCN-HOOK-MONITOR` ganhou `test_no_prompts::test_monitor_denies_a_push_to_the_default_branch`.

### Textos em vigor

Procurados no projeto todo: `pede|pedir|pergunt|confirm|ask` junto de push, merge, tag, publicação, allowlist, escrita externa, exclusão, deploy, nuvem, impasse, segredo, `gh`, release e force; e `ADR-0108`. Cobertos docs, README, HOW_TO_USE, templates, specs aceitas, schemas, código, testes, ADRs, Constitution, policies e CHANGELOG.

Os achados da rodada anterior fecharam:

- `python/aifw/permissions.py`: o comentário agora diz que com `allowlist` a escrita roda, na lista ou não.
- ADRs 0015, 0025, 0049, 0072, 0080, 0084 e 0094 ganharam a emenda no `Status:` e entraram na linha "Altera" do ADR-0108.
- ADRs 0037, 0056, 0082, 0090 e 0093 ganharam a nota no `Status:`.
- Os comentários de `test_fewer_prompts.py`, `test_ask_only_what_matters.py` e `test_hook_protections.py` dizem o que os testes afirmam.
- A lacuna do teste do Monitor foi coberta.
- `evidence/compare-main.md` foi refeita.

Os dois comentários de `.aifw/permissions.yaml` seguem desatualizados, como previsto na proposta.

### Notas

- Publicação roda sem aprovação, decisão da pessoa aprovada no plano; `policies/core.yaml` (`safety.destructive-human-approval`) não muda nesta mudança.
- A lista de CLIs e verbos de envio de segredo é finita, aceito pela pessoa.
- Alguns nomes de teste ainda dizem `_ask` e afirmam `deny`, mantidos por decisão da pessoa.
- Não verificado pelo QA: a suíte inteira (CI) e a busca de comandos que furem o hook (papel do adversário).

Resultado: aprovado
