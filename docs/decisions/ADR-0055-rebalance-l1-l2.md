# ADR-0055: Haiku no L1 SAFE e Sonnet direto no L2 FAST e L2 SAFE

- Status: aceita
- Complementa: ADR-0048, ADR-0053

## Contexto

Na cascata do ADR-0048, o L1 SAFE ia ao `aifw-executor` (Sonnet) e todo L2 passava pelo planejamento do Opus, com o `aifw-quick` (Haiku) executando o L2 FAST e o `aifw-qa` revisando L2 FAST e L2 SAFE. A pessoa achou o custo alto para o que essas classes pedem.

## Decisão

1. L1 SAFE: o `aifw-quick` executa a tarefa inteira; revisão por testes e gates.
2. L2 FAST: sem etapa de planejamento; o `aifw-executor` faz a tarefa inteira; revisão só por testes e gates, sem `aifw-qa`.
3. L2 SAFE: sem etapa de planejamento; o `aifw-executor` planeja e executa a tarefa inteira; o `aifw-qa` revisa sozinho.
4. O piso da delegação (ADR-0053) segue a tabela: `aifw-quick` basta em L1 FAST e L1 SAFE; `aifw-executor` é o mínimo no resto, `model: opus` em L3 CRITICAL. Subir continua permitido.
5. L1 CRITICAL, L2 CRITICAL e L3 não mudam, nem a governança do nível CRITICAL.

## Consequências

- Menos tokens de Opus e Sonnet nas classes de risco baixo e médio.
- L1 SAFE (risco médio) fica com Haiku e sem revisor; testes e gates são a única rede.
- L2 FAST e L2 SAFE executam igual; só o `aifw-qa` do SAFE os diferencia.
- Sem subagente planejador: quem executa planeja a própria execução, como em L1.
