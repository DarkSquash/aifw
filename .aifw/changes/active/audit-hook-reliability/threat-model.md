# Threat model: confiabilidade do hook e da aprovação

## Escopo e assets

- A decisão do hook em cada chamada de ferramenta (permitir, pedir, negar).
- O registro de aprovação humana de uma mudança (`approval.md`, gravado pelo hook a partir da resposta da pessoa).
- A regra do Stop (não concluir com código alterado depois da última verificação).
- O veredito do avaliador, que define o executor mínimo da delegação.
- O texto que sai da máquina para o serviço do avaliador (OpenRouter).

## Diagrama e trust boundaries

Claude Code → stdin JSON → `aifw-hook` → stdout JSON → Claude Code. Entradas não confiáveis: o texto do comando, o conteúdo de scripts lidos, a resposta do modelo avaliador, o conteúdo dos logs JSONL (podem estar truncados). Serviço externo: OpenRouter (só o avaliador). Stores: `.aifw/runs/`, `.aifw/assessments/`, `.aifw/changes/active/`.

## Actors

- A pessoa dona do projeto, que aprova no chat ou no terminal.
- O agente principal e os subagentes, que erram, não que atacam (ADR-0034, ADR-0037: o hook não é sandbox).
- Várias sessões e subagentes gravando ao mesmo tempo no mesmo log.

## STRIDE

| ID | Categoria | Cenário | Impacto | Controle | Evidência | Risco residual | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- |
| T-001 | Spoofing | Resposta que recusa o plano ("ok, cancela isso") é gravada como aprovação humana | Mudança L2/L3 executada sem aprovação | Aprovação só pela resposta inteira (REQ-AUTONOMY-APPROVAL-WHOLE-REPLY) | TEST-APPROVAL | Frase de aprovação fora da lista pede de novo | human:DarkSquash |
| T-002 | Tampering | Gravações simultâneas corrompem o log e o Stop deixa de bloquear | Conclusão sem verificação, sem aviso | Trava na escrita e leitura que pula linha ruim (REQ-HOOK-LOG-INTEGRITY) | TEST-JSONL | Sem trava disponível, grava como antes | human:DarkSquash |
| T-003 | Repudiation | Exceção engolida num handler não deixa rastro | Proteção desligada sem ninguém saber | Entrada `HookError` no log da sessão (REQ-HOOK-UTF8-OUTPUT) | TEST-HOOK-OUTPUT | O erro só aparece em `aifw runs show` | human:DarkSquash |
| T-004 | Information disclosure | Segredo em formato que o `redact` não cobre sai no texto enviado ao avaliador | Vazamento para serviço externo | `redact` único com os padrões do scan, no ponto de saída (REQ-ASSESSOR-REDACT) | TEST-VERDICT | Segredo sem formato conhecido continua saindo | human:DarkSquash |
| T-005 | Denial of service | Caractere fora do cp1252 derruba o hook e toda ferramenta é bloqueada como "hook não instalado" | Sessão parada com mensagem falsa | Saída UTF-8 com `backslashreplace`; erro vira `ask` (REQ-HOOK-UTF8-OUTPUT) | TEST-HOOK-OUTPUT | Falha antes do `main` ainda cai no bloqueio do settings | human:DarkSquash |
| T-006 | Denial of service | Serviço do avaliador lento segura cada mensagem por até 48 s | Sessão lenta | Uma repetição, 10 s no total (REQ-ASSESSOR-FAIL-FAST) | TEST-VERDICT | 10 s por mensagem com o serviço fora | human:DarkSquash |
| T-007 | Elevation of privilege | Mensagem seguinte ou falha do avaliador rebaixa o veredito e libera executor mais fraco | Tarefa crítica executada abaixo da cascata | Veredito só sobe na sessão (REQ-ASSESSOR-VERDICT-KEEP) | TEST-VERDICT | Sessão longa fica no nível mais alto | human:DarkSquash |
| T-008 | Elevation of privilege | Estreitar o casamento do núcleo fixo e da regra de aprovação libera uma escrita real | Agente grava `approval.md` ou aprova por comando | Cada caso liberado tem o vizinho que continua negado no mesmo teste (REQ-HOOK-CONTROL-NAMES, REQ-HOOK-APPROVAL-CALLS) | TEST-FALSE-BLOCKS | Evasão deliberada continua fora do escopo | human:DarkSquash |

## Abuse cases

- Replay: uma resposta anterior ao pedido não aprova (regra existente de horário, sem mudança).
- Race: dois subagentes gravando o log ao mesmo tempo (T-002).
- Custo induzido: erro permanente do serviço repetido a cada mensagem (T-006).
- Bypass por grafia do comando: fora do escopo por decisão registrada (ADR-0034, ADR-0037).

## Decisão e aprovação

Riscos T-001 a T-008 mitigados por esta mudança; riscos residuais aceitos como descritos. Aprovação: resposta da pessoa ao plano no chat, registrada pelo hook em `approval.md`. Decisão registrada no ADR-0074. Revisão futura: etapa 2 da auditoria (PRAC-21).
