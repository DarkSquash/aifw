# Revisão independente, rodada 1

O modelo externo não respondeu nas duas chamadas de cada revisor (`agy` pediu a permissão `command`, negada no modo plano). As duas revisões abaixo foram feitas pelo Claude, em contextos separados. Texto resumido dos relatórios.

## Security

Modelo: Claude (fallback); conversation_id: não se aplica

Achado 1, provado, média: em `python/aifw/shell.py`, `python_names` descarta o atributo quando a cadeia começa numa chamada ou num índice. `zmq.Context().socket(zmq.PUSH).connect(...)` passava por `external-write` e agora é `read-only`, enquanto `c = zmq.Context(); c.socket(...)` continua detectado. Contradiz o design ("import e uso continuam pedindo") e o ADR-0083 ("nomes usados"). Evidência: `python_names` com nomes neutros (`lib.Ctx().prop(1)` perde `prop`). O passo final foi conferido por leitura.

Ressalvas:

1. Código dentro de string que é executado (`timeit.timeit("requests.post(...)")`, `runpy.run_module(...)`, `page.evaluate("fetch(...)")`) deixou de ser lido.
2. `fetch(` em Python não casa mais; é padrão de JavaScript, impacto baixo.
3. Um script perto de 1 MB levou 4,8 s no pior caso; o hook tem limite de 10 s.
4. Vulnerabilidades conhecidas e hashes de `pytest-xdist` 3.9.0 e `execnet` 2.1.2 não foram conferidos na fonte (consulta negada pelo modo automático).

Conferido sem achado: código ilegível, imports, detecção de aprovação e de mensagem forjada, `tools` dos executores, permissões da CI e `.gitignore`.

## Adversário

Modelo: Claude (fallback); conversation_id: não se aplica

Achados provados: nenhum. Cerca de 40 comandos comparados com o `ast` desligado e ligado.

Ressalvas:

1. O critério de menos de 35 mil tokens no executor real não foi medido.
2. Código passado como string a `timeit`, `cProfile.run` ou `runpy` deixou de pedir (reproduzido na classificação).
3. O falso alarme continua com aspas escapadas em `python -c "..."` e com script salvo com BOM; o erro é para o lado seguro.
4. Não há evidência da suíte no Linux até a CI rodar.
5. O ADR-0037 não tem a linha de emenda do ADR-0083.

Resultado: reprovado
