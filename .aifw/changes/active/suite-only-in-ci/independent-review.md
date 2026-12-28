# Revisão independente — suite-only-in-ci

Modelo externo de Security e Adversário: gemini-4-neon-high. Rodadas anteriores em `evidence/independent-review-1.md` e `evidence/independent-review-2.md`.

## Security

Rodada 2, conversa ca508db1-d094-49b7-a1a2-f2de51ae8eba, sobre 7a11b90. O achado da rodada 1 (nível desconhecido contava como verificação sem o gate `tests`) foi corrigido, com a reprodução refeita. Nenhum achado novo; nenhuma decisão de permissão mudou.

Ressalvas: com flags repetidas, o hook pode ler um valor diferente do argparse; nível desconhecido conta quando existe algum gate `tests`, como antes. Só têm efeito em projeto com o gate em parte dos níveis.

## Adversário

Rodada 2, conversa edfce2e2-3f4f-404a-911d-741292e933b9, sobre 7a11b90. Os oito achados da rodada 1 foram corrigidos; nenhum achado novo provado.

## QA

Reconferência em 8bfef96. O defeito da rodada 2 (faltava a exceção do `aifw-tester` na spec, no ADR e nos docs) está corrigido.

| Critério | Resultado | Evidência |
|---|---|---|
| `validate` L2 não executa o pytest | ok | `.aifw/gates.yaml` sem o gate `tests`; nenhum entre os executados |
| Sem o gate, só o teste satisfaz o Stop; com o gate, igual a antes | ok | `tests_python/test_verification.py` |
| Mesmos casos, em até metade do tempo da `main` | ok | 575 em 114,69 s contra 590 em 48,26 s, `evidence/tests-timing.md` |
| Jobs `verify` do PR com a suíte inteira | pendente | só com o PR aberto |
| Textos sem contradição | ok | busca da rodada 2 e correção |

Testes ligados ao diff em 7a11b90: 669 passando; `test_hook_protections.py` com um processo, 463 passando.

Ressalvas: a descrição do `aifw-qa.md`, a proposta e o design resumem a regra sem a exceção do tester; a regra "este `validate` não roda teste" está em três lugares do código, e o nome `idle` é pouco claro.

Resultado: aprovado com ressalvas
