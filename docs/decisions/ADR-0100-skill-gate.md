# ADR-0100: Skills obrigatórias por tipo de tarefa

- Status: accepted. Emendado pelo [ADR-0110](ADR-0110-my-style.md) (a tabela do template ganha o pacote exigido "Código" e `aifw claude install` passa a copiar a skill `my-style`)
- Date: 2026-12-27
- Impact: L2
- Change: `skill-gate`
- Amends: ADR-0016 (`aifw claude install` instalava só o comando `/aifw`, não havia hook global e projetos sem AIFW não carregavam hook) e ADR-0013 (item 2, `grill-me` como alternativa)

## Contexto

Desde 5 de outubro, 72 das 92 skills do usuário nunca foram usadas. Subagentes com uma skill citada no pedido carregaram alguma em 87 de 123 casos; sem citação, em 13 de 121. A pessoa pediu uso obrigatório, não sugerido. O `aifw-hook` só roda em projeto com `aifw.yaml`, e das pastas de projeto dela só o próprio aifw o tem.

## Decisão

- Hook de usuário separado, `aifw-skills` (`python/aifw/skill_gate.py`), registrado em `~/.claude/settings.json` por `aifw claude install`; vale em todo projeto.
- Uma fonte só: `~/.claude/skill-packs.yaml`, criada do template uma vez e editada pela pessoa. Modos `required` (o hook nega), `suggested` e `remind`.
- Nega: editar arquivo ou rodar comando coberto sem a skill carregada por aquele agente; delegar a subagente que edita sem a linha `Skills:`.
- Falha aberta: erro, tabela inválida, transcrição ilegível ou skill não instalada liberam; a terceira tentativa com o mesmo motivo também. Arquivo na pasta temporária do sistema não é cobrado; negações iguais em menos de 5 segundos contam como uma.

## Alternativas recusadas

- Regra dentro do `aifw-hook`: não alcança projeto sem `aifw.yaml`.
- Só texto no `CLAUDE.md`: já era sugestão, e os números acima são o resultado.

## Consequências

- Cerca de 10 mil tokens na primeira tela editada por agente; `Skills: nenhuma (motivo)` dispensa um ajuste pequeno.
- Um processo por edição e por delegação.
- Prova que a skill foi carregada, não seguida; escrita pelo terminal não é vista; o formato da transcrição é interno ao Claude Code e pode mudar.

## Reversão

`enabled: false` na tabela desliga na hora, e o próximo `aifw claude install` tira o hook. Nenhum dado é migrado.
