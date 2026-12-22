# Contexto inicial do executor

- Antes: 66.022 tokens na primeira chamada do `aifw-executor` que implementou esta mudança (2026-12-22).
- Depois: não medido. O Claude Code lê os subagentes ao abrir a sessão. Depois de `aifw claude enable`, duas chamadas nesta mesma sessão ainda usaram a definição antiga (63.780 tokens na primeira, com `Agent` e conectores na lista da segunda).
- Referência: o `aifw-qa`, com lista limitada, começa com cerca de 26 mil tokens (PRAC-32).
- Pendente: medir na primeira sessão nova que chamar o `aifw-executor`. O critério é menos de 35 mil tokens.
