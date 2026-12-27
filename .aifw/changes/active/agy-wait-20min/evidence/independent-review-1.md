# Revisão independente: agy-wait-20min (PRAC-63)

## QA

Revisor único (L2 SAFE): eixos Standards e Spec, rodada 1.

### Reprovação: entrada não lançada do CHANGELOG ficou falsa

- `CHANGELOG.md:36`, dentro de `## Não lançado` (a primeira versão lançada, 0.5.0, começa na linha 144), ainda afirma que "o `agy` roda com `timeout 600`, esperado em laços de até 165 s".
- O que contradiz: `templates/claude/agents/aifw-adversary.md:36` e `templates/claude/agents/aifw-security.md:48` usam `timeout 1200`. A próxima versão sairia com as duas afirmações (a linha 36 e a linha nova, que diz 20 min).
- Contraria também o critério 4 da proposta. A proposta trata "entradas antigas do CHANGELOG" como histórico, mas só as de versões lançadas contam como histórico.
- Correção de uma linha: na linha 36, trocar o número ou anotar "(1200 s desde o ADR-0097)".

### Critérios de aceitação e cenário

| Item | Evidência | Situação |
|---|---|---|
| Os dois templates rodam o `agy` com `timeout 1200` | `aifw-adversary.md:33,36`, `aifw-security.md:45,48`; `tests_python/test_cascade_new_roles.py:355,364` | coberto |
| As repetições do laço somam pelo menos o limite, conferido por teste | `test_cascade_new_roles.py:367-370`: 8 x 33 x 5 = 1320 >= 1200; com "até 4 vezes" daria 660 e falharia (conta, não rodei a mutação) | coberto |
| Tempo esgotado vai para "Neon indisponível" sem nova tentativa | frase intacta nos dois templates; `test_cascade_new_roles.py:366` | coberto |
| Nenhum texto em vigor afirma 600 s | ver "Textos em vigor" | falha em `CHANGELOG.md:36` |
| SCN-ROLES-NEON-PACKAGE | os testes acima; `test_cascade_new_roles.py` passou isolado junto com o teste citado em "Gates" (79 passed) | coberto |

### Gates

`aifw validate --change agy-wait-20min --write` (Python 3.14, venv do scratchpad), uma vez: **blocked**, exit 2.

- Passaram: manifest, project-map, context-integrity, typecheck, lint, secret-scan, cli-docs.
- Falhou: `tests`. O `.pytest_cache/v/cache/lastfailed` aponta um só teste, `tests_python/test_indirect_code.py::test_scripts_calling_scripts_many_times_stay_fast` (limite de 3 s de relógio).
- Esse teste passou rodado isolado. O diff não toca código Python de produção. Hipótese: variação de tempo sob `-n auto`.
- `evidence/validation.json` ficou com `blocked`: depois da correção, valide de novo (o archive exige validação sem bloqueios).

### Textos em vigor

Termos procurados no projeto: `600`, `10 min`, `dez minutos`, `até 4 vezes`, `660 s`, `timeout 600`, `1200`, `20 min`, `ADR-0078`, `ADR-0097`, `REQ-ROLES-NEON`, `SCN-ROLES-NEON`, `agy`.

- `CHANGELOG.md:36`: defeito acima.
- `.aifw/specs/current/cascade-roles.yaml:45,53`: ainda 600. O delta modifica o requisito e o `aifw spec archive` o aplica; arquivar antes do PR e conferir as duas linhas.
- `docs/decisions/ADR-0078-review-delays.md` (600 no corpo): emendado no ponto, com o status apontando o ADR-0097. Histórico.
- `docs/decisions/ADR-0073-parallel-review-round.md:18`: ainda cita `timeout 600 agy`. Ressalva abaixo.
- `docs/quality-gates.md:24` e `python/aifw/gates.py:50`: 600 s é o limite dos gates, fora do escopo.
- `docs/claude-code.md`, templates e README/skill: atualizados ou sem o número.

A mudança traz ADR-0097, emenda no status do ADR-0078, `docs/claude-code.md` e CHANGELOG com "Atenção ao atualizar".

### Eixo Spec

Fora do defeito acima: nada faltando, nada além do pedido. Os não objetivos (nova tentativa, fallback, limite dos gates, laço do aifw-qa) ficaram intactos.

### Eixo Standards

Fontes: `AGENTS.md`, `CONSTITUTION.md` e a lista de smells da skill `code-review`. Sem violação e sem smell que valha apontar.

### Ressalvas (não reprovam)

- `ADR-0073:18` cita o comando antigo. A frase sobre o macOS continua verdadeira e o status já remete ao ADR-0078, que remete ao 0097. A mudança do ADR-0078 atualizou esse número ali; vale atualizar de novo.
- Nenhuma evidência de uma espera acima de 600 s dentro de subagente: os 328 s e 271 s do ADR-0097 caberiam no limite antigo, e o próprio ADR diz que os 660 s foram medidos só na sessão principal.
- Não verifiquei a afirmação do ADR-0097 sobre o padrão do `--print-timeout` do `agy`, nem os tempos medidos em 25 e 26/12.

Resultado: reprovado
