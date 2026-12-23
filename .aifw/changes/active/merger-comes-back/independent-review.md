# Revisão independente — merger-comes-back

## Security

Modelo: gemini-4-neon-high; conversation_id: d755eb04-655c-41bd-b114-ea8f38e88f67 (status SUCCESS)

Escopo: o diff da mudança (instruções de agentes, docs, ADR-0085, CHANGELOG e dois testes de texto), a spec e a proposta. Modelo de ameaça: erro acidental de agente.

Achados provados: nenhum.

Conferido no repositório:
- O UUID em `docs/merger.md` é o `mergerAgentId` já versionado em `aifw.yaml:29`, não um segredo.
- O passo 3 do Merger continua barrando L3 CRITICAL, `metadata.level: L3` e dúvida de nível, mesmo que a issue chegue a ele por engano.
- Freios contra ciclo: o Craude só devolve quando o responsável é o Merger, e a sessão para na terceira recusa.

Ressalvas:
1. `references/multica.md`: a devolução depois da recusa não repete `metadata.level: L3`. O passo 3 do Merger barra; o custo é uma execução a mais.
2. Passo 8 do Craude: há uma janela de corrida entre ler o responsável e atribuir. O Merger reexecuta as checagens, então não há merge indevido.
3. `references/multica.md`: a "terceira recusa" não diz onde conferir a contagem.

Correção: as ressalvas 1 e 3 foram corrigidas antes do QA.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 5ecdc264-a350-435e-980e-e5d6313b9310

Escopo: eixo Spec (REQ-WORK-MERGER-RETURN e os três cenários), diff inteiro, `docs/merger.md`, `references/multica.md`, `SKILL.md`, `hook_session.py`, evidência e design.

Achados provados: nenhum.

Ressalvas e destino:
1. A regra da recusa só estava em `multica.md`, que ninguém manda reler depois de compactar. Corrigida: frase no `SKILL.md`.
2. A devolução depois da recusa não conferia o responsável; se a issue ainda estivesse com o Merger, atribuir não o acordaria. Corrigida.
3. Falha persistente na segunda chamada do Craude deixa a issue sem responsável. Corrigida: atribui ao usuário e comenta. Continua o risco de o Craude cair entre as duas chamadas.
4. UUID do Merger gravado no passo 8 do Craude. Aceita: já era assim, e o Craude só atende este projeto.
5. `multica.md` não citava `metadata.level: L3` na devolução. Corrigida.
6. Sem teto para conflitos repetidos. Aceita: cada volta vem de uma mudança nova na main; o wakeup para em 20 disparos.
7. O passo 8 cita os passos 4 e 5 do Craude, que não estão no repositório. Aceita.
8. A contagem da terceira recusa dependia da memória da sessão. Corrigida: conta pelos reviews do PR.
9. A evidência não cobria a recusa. Corrigida: `evidence/live-return.md`, item 4.
