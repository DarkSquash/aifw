# Comparação com a main (a466bd6)

## Política deste repositório

`python scripts/compare_hook.py --extra <604 comandos montados>`, 19.677 comandos.

- Sessão: 165 mais livres, 308 mais rígidos. Revisor: 35 mais livres, 80 mais rígidos.
- `deny` para livre na sessão: nenhum.
- `ask` para livre: escrita externa, publicação, citação de arquivo de segredo sem envio, chave que só autentica, certificado público lido por `openssl` e citação de SQL.

## Todas as políticas

`evaluate` das duas versões em 3.599 comandos (montados e dos testes), sob nove políticas: a deste repositório; `destructiveChanges: denied`; `externalServices.writes` `denied` e `human-approval`; `remoteMutation` `human-approval`, `denied` e `autonomous`; dados `confidential` e `restricted`.

- `deny` para livre: 46, todos com `destructiveChanges: denied` e todos citação de SQL (`grep`, `sed`, `jq`, `git log --grep`, texto de issue, nome de teste, mensagem de migração, `echo > arquivo`). Nas outras oito, nenhum.
- `deny` para `ask`: nenhum.

O script de comparação por política é avulso e não está no repositório. `compare_hook.py` só usa a política do repositório; foi por isso que o PR 103 afirmou antes, sem prova para as outras, que nenhum `deny` virava livre.
