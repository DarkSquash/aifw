# Revisão independente — rodada 2

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 5f2ce107-5d0b-4460-92e9-cd178297a918

Escopo: só a correção dos três achados da rodada 1 (`evidence/independent-review-1.md`) e defeitos que ela tenha criado, no diff desde a revisão anterior. Nenhum achado provado.

Achados da rodada 1, todos corrigidos. Reproduzido chamando `blueprint_sections` (`python/aifw/intake.py:77-89`):

1. Título dentro de bloco cercado: um bloco com `## Padroes` já não cria a seção.
2. Título `#` depois da última seção vazia: a seção sai vazia.
3. `#42 ...` e `#0055FF ...`: contam como texto.

Também conferidos sem defeito: `## Dados ##`, `## C#`, seção só com subtítulo, cerca indentada em lista e cerca de quatro crases com três dentro. `tests_python/test_intake_blueprint.py`: 21 passaram.

Ressalvas (borda de Markdown, não reprovam):

- Linha que começa com código inline de três crases, seguida mais adiante de um bloco cercado, engole as seções entre as duas (`intake.py:81`). Reproduzida: `Padroes` e `Riscos` somem. O efeito é visível: o mapa sai `invalid` e cita as seções.
- Não reproduzidas, só lidas no regex: o fechamento da cerca aceita texto depois do delimitador; cerca sem fechamento não é reconhecida e um `##` dentro dela volta a contar; `<!--` literal dentro de cerca, com `-->` depois, apaga o trecho entre os dois; título com um a três espaços antes não é reconhecido (anterior ao diff); linha de código indentado com quatro espaços começando por `# ` não conta como texto.
- `generate_cli_reference.py --check` não foi rodado (o hook nega a revisor); o texto da ajuda em `cli.py` e em `docs/cli-reference.generated.md` foi conferido por leitura. Suíte completa, lint, formato e build não foram rodados.
