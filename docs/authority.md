# Hierarquia de autoridade

## Duas perguntas diferentes

1. **Quem pode decidir?** Humano, Constitution, Charter/ADR/contrato, regras do projeto.
2. **Qual default técnico prevalece?** Core invariant, preferência pessoal, capability profile, stack profile, projeto.

Misturar essas perguntas permitiria que um profile técnico substituísse uma decisão do produto. O AIFW não permite isso.

## Ordem normativa

```text
aprovação e intenção humana explícita
        ↓
Constitution + core invariants irrenunciáveis
        ↓
Project Charter + ADRs + contratos aprovados
        ↓
regras específicas do projeto
        ↓
stack profile
        ↓
capability profile
        ↓
preferências pessoais
        ↓
heurística temporária do agente
```

Nenhum comando calcula essa ordem (ADR-0076): ela orienta quem decide e o agente que aplica as regras. Core invariants não substituíveis valem sempre. Para rules substituíveis, project > stack > capability > personal. Conflito na mesma camada pede decisão humana.

## Regra bem formada

Toda regra possui ID estável, versão, palavra normativa (`MUST`, `MUST_NOT`, `SHOULD`, `MAY`), declaração, escopo, justificativa, owner, modo de enforcement, evidências, fonte e `overridable`.

## Overrides

Um override legítimo:

- referencia o mesmo rule ID;
- vem de camada com autoridade suficiente;
- explica por que o contexto exige a diferença;
- não enfraquece regra irrenunciável;
- é persistido e testado.

Não há exceção temporária (ADR-0047): mude a regra ou registre uma ADR. Mudança na Constitution/core é L3.

## Onde as regras ficam

A [Constitution](../CONSTITUTION.md) traz os princípios irrenunciáveis e `policies/core.yaml` as regras do núcleo. Os profiles ficam em `profiles/` e as regras do projeto em `.aifw/project-rules.yaml`, opcional.

A política de permissões (`.aifw/permissions.yaml`) vale como autorização permanente para a escrita externa e a publicação que libera. A política padrão não libera apagar dados em banco remoto, force push sem lease, apagar branch remota, mudar a branch padrão nem deploy de produção; só a pessoa muda isso. `remoteMutation: autonomous` é escolha da pessoa, e `--force-with-lease` em branch de trabalho roda. Com dados `confidential` ou `restricted`, o projeto só escreve em serviço externo da allowlist e não publica; push e deploy seguem as próprias chaves da política. O hook aplica estas regras aos comandos que reconhece; nos outros, elas continuam valendo para o agente. (Constitution §9, ADR-0111)
