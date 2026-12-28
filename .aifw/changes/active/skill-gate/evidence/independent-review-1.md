# Revisão independente — skill-gate, rodada 1

Modelo externo: gemini-4-neon-high, por `aifw-security` (conversa fa9ecb70-4e0a-4cf3-9bf6-6a03bcd50231) e `aifw-adversary` (conversa 83a65e5a-b255-49c7-8d41-67b6ba1be564), sobre `round1.diff`.

## Security

- S1 (baixa, provado): `aifw claude install` apaga hook do usuário que só compartilha o prefixo `aifw-skills` (`claude.py`, `skill_gate_hook`).
- Ressalvas: `agent_id` sem saneamento; escrita do `settings.json` fora do `try`, com `.tmp` deixado em caso de falha; comando vazio na tabela casa com quase tudo.

Resultado: reprovado

## Adversário

1. Média, provado: skill de plugin ou synced citada sem prefixo não é exigida.
2. Média, provado: tabela ausente e erro do hook liberam sem avisar.
3. Média, provado: `*openapi*` casa o caminho inteiro e nega arquivo que não é contrato.
4. Baixa, provado: menção a `gh pr create` num texto é negada.
5. Baixa, provado: crases em volta de `nenhuma` anulam a dispensa e dispensam o motivo.
- Ressalva: três escritas na mesma resposta gastam as duas negações antes de o agente ver a primeira.
- Ressalva: não verificado se o Claude Code mantém handlers com o mesmo comando e `if` diferentes.

Resultado: reprovado
