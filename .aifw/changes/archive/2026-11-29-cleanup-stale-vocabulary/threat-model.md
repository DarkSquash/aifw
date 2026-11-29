# Threat model — Limpar vocabulário antigo pós-ADR-0050

Mudança só de texto normativo, documentação e specs aceitas; nenhum código, hook, gate ou formato muda.

- Ameaça: um agente lê "exceção temporária" em `docs/authority.md` ou "conformance eval" em `policies/core.yaml` e tenta pedir uma exceção ou rodar um comando removido. Mitigação: o texto passa a dizer o que o hook faz.
- Ameaça: spec aceita que descreve uma revisão mais fraca ou mais forte que a do código faz o revisor aprovar ou reprovar contra o contrato errado. Mitigação: requisitos conferidos contra `assessment.py` e os testes; revisão adversarial.
- Fora do escopo: contorno deliberado do hook.
