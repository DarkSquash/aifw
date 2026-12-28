# Revisão independente: blueprint-review

## Security

Modelo: gemini-4-neon-high; conversation_id: bccde04c-0a1f-441a-a0ac-e7e6f61493cf

Achados provados: nenhum. O hook e o `permissions.yaml` não estão no diff; os caminhos novos são constantes; não há shell, desserialização, dependência nem segredo novo; as mensagens não reproduzem o conteúdo dos arquivos; as regex novas não têm backtracking catastrófico (100 mil caracteres em 0,018 s); sem ciclo de import.

Ressalvas:

1. `gates.py`, `map_line` e `marked_lines`: com linhas contraditórias ou arquivo malformado (valor entre crases, cerca de crases sem fechamento, cerca `~~~`), o gate pode passar havendo um `desatualizado`. Sozinho, o valor entre crases falha fechado.
2. `intake.py`, `review_gap`: `Digest:` e `Resultado:` não são ligados entre si; resposta anexada em vez de regravada aproveitaria um `aprovado` antigo.
3. `gates.py`, `review_result`: lê `utf-8`, não `utf-8-sig`; com BOM na primeira linha, falha fechado.
4. Apagar ou renomear o mapa desliga a exigência da linha, como diz a spec ("quando existe"); a remoção aparece no diff.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 052a6290-4278-4c26-bf6f-3c913e6b73fb

Achados provados: nenhum. Critérios 1 a 4 se comportam como descritos (56 testes dos dois arquivos e sondas fora do repositório); nenhum texto em vigor achado contra o critério 5.

Ressalvas (severidade baixa):

1. `gates.py`, `marked_lines`: só a cerca de três crases é reconhecida; `Mapa:` dentro de `~~~`, de bloco indentado ou de cerca aninhada conta. A leitura de `Resultado:` já era assim.
2. `intake.py`, `review_gap`: o mesmo ponto 2 do Security; `docs/project-intake.md` dizia "terminar em", e o código não exige que a linha seja a última.
3. `gates.py`, `map_line`: valor entre crases não é reconhecido; `atualizado, falta a tabela` passa.
4. `intake-impasse.md` não pedia a leitura de `revisao.md`, sem a qual o hook nega a primeira delegação ao `aifw-qa`.
5. `review_result` com BOM: o mesmo ponto 3 do Security, anterior à mudança.

Depois desta etapa, só texto mudou: `intake-impasse.md` pede a leitura de `revisao.md` e a regravação do arquivo inteiro (ressalvas 2 e 4), e `docs/project-intake.md` descreve a linha `Resultado:` como o código a lê (ressalva 2).
