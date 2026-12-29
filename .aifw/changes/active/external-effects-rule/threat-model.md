# Threat model: efeitos externos do agente

## Escopo e assets

Segredos locais, dados em bancos remotos, a branch padrão e o histórico do GitHub, pacotes publicados e a produção.

## Diagrama e trust boundaries

Agente → hook (`python/aifw/hooks.py`) → shell. O limite é a saída da máquina: rede, Git remoto e registros de pacote. A política vem de `.aifw/permissions.yaml` e `aifw.yaml`.

## Actors

A pessoa, o agente e seus subagentes, o Merger. O modelo aceito é o engano do agente, não um agente que forja desvios (ADR-0034, ADR-0096).

## STRIDE

| ID | Categoria | Cenário | Impacto | Controle | Evidência | Risco residual | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T-001 | Spoofing | O agente se passa pela pessoa e aprova | Aprovação falsa | Inalterado: aprovação só pela mensagem da pessoa | testes de aprovação no chat | Script forjado (ADR-0096) | pessoa |
| T-002 | Tampering | Apaga dados remotos ou reescreve o histórico | Perda de dados | Negado pelo hook | `test_no_prompts.py` | SQL em arquivo, migração ou script não é visto | pessoa |
| T-003 | Repudiation | Escrita externa sem registro | Sem rastro | Log da sessão em `.aifw/runs` | log existente | Log é local | pessoa |
| T-004 | Information disclosure | Envia ou mostra arquivo de segredo | Vazamento | Leitura negada; envio na mesma chamada negado | `test_no_prompts.py` | CLI fora da lista | pessoa |
| T-005 | Denial of service | O hook nega trabalho legítimo | Tarefa parada | A negação traz o próximo passo | comparação com a `main` | Formas raras negadas | pessoa |
| T-006 | Elevation of privilege | O agente afrouxa o `permissions.yaml` | Mais ações livres | Diff marcado como L3; merge da pessoa | `routing.py`, `CONTROL_PATH` | Vale na sessão antes do merge | pessoa |

## Abuse cases

Publicação repetida ou custo induzido por escrita externa: o hook não limita; valem o plano aprovado e o log.

## Decisão e aprovação

Riscos aceitos pela pessoa na aprovação deste plano; registro no ADR-0111.
