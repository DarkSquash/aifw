# Threat model

- Ativo: o freio que para um agente que insiste numa correção errada.
- Ameaça: mais tentativas em L2/L3 antes do congelamento, com mais mudanças acumuladas no caminho.
- Controles mantidos: alterações destrutivas param na primeira falha, a estratégia repetida abre o caso na hora, a aprovação humana e o merge de L3 CRITICAL pela pessoa não mudam.
- Fora do escopo: agente adversário que reescreve a mesma ideia com outras palavras (limite já registrado no ADR-0076).
- Permissões, segredos, rede e arquivos do hook não são tocados.
