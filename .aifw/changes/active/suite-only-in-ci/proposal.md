# Proposal — Suíte inteira só no CI, testes pesados e QA em paralelo (PRAC-78)

## Intent

Encurtar a validação. Nos PRs 88 a 95 houve 16 validações locais com a suíte inteira (cerca de 2h15) e 1h30 de conversas paradas esperando a vez dela. Qualquer mudança depois da validação, inclusive trazer a `main`, invalida o relatório e repete a suíte, que o CI do PR roda outra vez.

## Scope

1. O gate `tests` sai do `.aifw/gates.yaml` deste repositório. A suíte inteira roda no CI do PR (Windows e Linux), já obrigatório para o merge. No PC rodam só os testes ligados à mudança.
2. Skill e subagentes: num projeto sem o gate `tests`, a suíte é do CI obrigatório do PR; o `aifw-qa` roda os testes ligados ao diff e o `aifw validate`, sem suíte avulsa. Com o gate, nada muda.
3. Hook: `aifw validate` só conta como verificação para o Stop quando o nível tem o gate `tests`. Sem ele, vale o teste localizado.
4. `test_hook_protections` usa um repositório por módulo; `test_verification` copia um modelo já commitado.
5. Da rodada 2 em diante, o `aifw-qa` roda em paralelo com a reconferência do `aifw-adversary`.

## Non-goals

- Mudar o gate `tests` de outros projetos ou do scaffold.
- Reduzir as rodadas do `agy`, trocar o modelo externo ou mudar o CI.
- Apagar ADRs substituídos.

## Acceptance

- `aifw validate --level L2` neste repositório não executa o pytest.
- Sem o gate `tests`, editar código e rodar só `aifw validate` não satisfaz o Stop; rodar um teste satisfaz. Com o gate, o comportamento é o atual.
- Os dois arquivos de teste mantêm os mesmos casos, todos passando, em até metade do tempo da `main`, medidos em sequência com 5 processos.
- Os dois jobs `verify` do PR passam com a suíte inteira.
- A skill, o `aifw-qa`, as specs, o ADR-0106 e o CHANGELOG descrevem a regra nova, sem texto em vigor que a contradiga.
