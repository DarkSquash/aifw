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

## QA

Perfil de revisão: completo (L2 CRITICAL; security e adversário rodaram).

Gate: `aifw validate --change merger-comes-back --write --json` rodado uma vez (saída em `evidence/validation.json`). Passaram build, cli-docs, context-integrity, lint, manifest, project-map, secret-scan, session-conformance, tests (suíte inteira) e typecheck. O único bloqueio era `independent-review`, por faltar a linha `Resultado:`, que este arquivo agora traz. `evidence/tests.txt`: 87 passed nos dois arquivos de teste da mudança, rodados depois da última edição do `SKILL.md`.

Critérios da proposta:
- Issue já no Merger: os comandos do Craude iniciam nova execução. Coberto por `docs/merger.md` (seção "Devolução pelo Craude", `--unassign` antes de `--to-id`), pelo teste `test_conflict_agent_returns_issue_by_unassign_then_assign` e por `evidence/live-return.md` itens 1 e 2 (1 execução antes, 2 depois; sem a troca, nada).
- Issue com o usuário: o Craude não a passa ao Merger. Coberto por "Responsável é outro, ou ninguém: não mude a atribuição" (mesmo teste) e por `live-return.md` item 3 (2 execuções antes, 2 depois).
- Skill manda devolver depois da recusa e parar na terceira: `references/multica.md` linha 9 e `SKILL.md` linha 49, com `test_skill_returns_refused_pr_to_merger`; `live-return.md` item 4 traz a evidência em issues reais (PRAC-34, 39, 38).
- `REQ-WORK-MERGER-RETURN` e os três cenários têm teste e evidência em `traceability.yaml`; o ADR-0085 existe e emenda os ADR-0069 e 0071 no Status; CHANGELOG e `docs/claude-code.md` citam a devolução.

Textos em vigor que a mudança podia ter deixado falsos: busquei no projeto todo (fora de `archive/`, `runs/` e do histórico do CHANGELOG) "atribui de volta", "assign Merger", "rerun-task", "Em revisão", "volta ao Merger" e o texto antigo dos trechos trocados no `SKILL.md`. Nada falso: o passo 4 do Merger foi atualizado, e os passos 3, 6 e 9 de `docs/merger.md` ("atribua de volta ao usuário") seguem certos. O item 9 do ADR-0069 ("o Craude resolve e devolve a issue ao Merger") continua verdadeiro e agora aponta o ADR-0085. A cópia `.claude/skills/aifw-workflow/SKILL.md` ainda tem o texto antigo, mas é gitignored e `aifw claude enable` a regenera (o CHANGELOG avisa).

As quatro trocas do `SKILL.md`: "sem perguntar e sem esperar" para "sem perguntar nem esperar", "numa thread na nuvem" para "na nuvem", "quando o projeto é o próprio aifw" para "no próprio aifw", e "sem `spec.multica`, você resolve" para "sem ele, você resolve". Nenhuma regra se perdeu: as três primeiras são equivalentes e nenhum teste fixava o texto antigo (a suíte inteira passou); a quarta mantém a regra mas ficou ambígua (ressalva 1).

Standards: instruções e docs em português, formato dos ADRs e do CHANGELOG igual ao dos vizinhos, testes de texto na convenção dos arquivos onde entraram, sem código novo. Nada a apontar.

Ressalvas (sem prova de falha, juízo):
1. `SKILL.md` linha 49: "sem ele, você resolve" é ambíguo, porque "ele" pode ser `spec.multica` (sentido original), `conflictAgentId` ou o agente de conflitos. O sentido pretendido é o antigo; voltar a "sem `spec.multica`" custa poucos caracteres e remove a dúvida.
2. `live-return.md` provou o passo 8 com o Craude acordado "para executar só o passo 8" numa issue sem PR, não com um conflito real; o item 4 usa issues reais, mas só para a atribuição pela sessão. Os testes do repositório são de presença de texto, não de comportamento: o comportamento depende das instruções gravadas na Multica, que o repositório não confere.
3. O passo 8 do Craude cita os passos 4 e 5 das instruções dele, que não estão no repositório (já aceito pelo adversário).

Resultado: aprovado com ressalvas
