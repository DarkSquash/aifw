# Comparação com a main (a466bd6)

## Política deste repositório

`python scripts/compare_hook.py --extra <509 comandos montados>`, 19.487 comandos.

- Sessão: 133 mais livres, 264 mais rígidos. Revisor: 16 mais livres, 62 mais rígidos.
- `deny` para livre na sessão: nenhum.
- `ask` para livre: escrita externa, publicação, citação de arquivo de segredo sem envio, chave que só autentica, certificado público lido por `openssl` e citação de SQL.

## Todas as políticas

`evaluate` das duas versões em 3.491 comandos (montados e dos testes), sob nove políticas: a deste repositório; `destructiveChanges: denied`; `externalServices.writes` `denied` e `human-approval`; `remoteMutation` `human-approval`, `denied` e `autonomous`; dados `confidential` e `restricted`.

- `deny` para livre: 24, todos com `destructiveChanges: denied` e todos citação de SQL (`grep`, `sed`, `jq`, `git log --grep`, texto de issue, `echo > arquivo`). Nas outras oito, nenhum.
- `deny` para `ask`: nenhum.

O script de comparação por política é avulso e não está no repositório. `compare_hook.py` só usa a política do repositório; foi por isso que o PR 103 afirmou antes, sem prova para as outras, que nenhum `deny` virava livre.
