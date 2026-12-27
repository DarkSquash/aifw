# Revisão independente: agy-wait-20min (PRAC-63)

## QA

Revisor único (L2 SAFE): eixos Standards e Spec, rodada 2. Rodada 1: `evidence/independent-review-1.md`.

### Achado da rodada 1

Resolvido. `CHANGELOG.md:36` agora diz "`timeout 600` (1200 desde o ADR-0097)".

### Diff desde a rodada 1

- `docs/decisions/ADR-0073-parallel-review-round.md:18`: `timeout 1200 agy`, igual aos templates. A ressalva correspondente saiu.
- `docs/decisions/ADR-0097-agy-wait-20min.md:21`: passa a registrar 661 s dentro de subagente, saída 0, 4 chamadas do laço. Coerente com o laço (4 x 165 = 660 s). Ver ressalva.
- Nada de novo nos templates nem no teste.

### Critérios de aceitação e cenário

| Item | Evidência | Situação |
|---|---|---|
| Os dois templates rodam o `agy` com `timeout 1200` | `aifw-adversary.md:33,36`, `aifw-security.md:45,48`; `tests_python/test_cascade_new_roles.py:355,364` | coberto |
| As repetições do laço somam pelo menos o limite, conferido por teste | `test_cascade_new_roles.py:367-370`: 8 x 33 x 5 = 1320 >= 1200 | coberto |
| Tempo esgotado vai para "Neon indisponível" sem nova tentativa | frase intacta nos dois templates; `test_cascade_new_roles.py:366` | coberto |
| Nenhum texto em vigor afirma 600 s | busca por `timeout 600` e `600 s` | coberto, com o archive pendente (ressalva) |
| SCN-ROLES-NEON-PACKAGE | gate `tests` | coberto |

### Gates

`aifw validate --change agy-wait-20min --write` (Python 3.14, venv do scratchpad), uma vez: **pass**, exit 0.

Passaram: manifest, project-map, context-integrity, typecheck, lint, tests, secret-scan, cli-docs. O teste de tempo de `test_indirect_code.py`, que falhou na rodada 1, passou desta vez.

### Textos em vigor

Termos procurados nesta rodada: `timeout 600`, `600 s`, `não foi medido`. A busca completa está na rodada 1.

O que resta com 600: o corpo do ADR-0078 (emendado no ponto), a linha 36 do CHANGELOG (anotada), o ADR-0097 (contexto), `docs/quality-gates.md:24` (limite dos gates, outro assunto) e `specs/current` (abaixo).

### Ressalvas (não reprovam)

- `.aifw/specs/current/cascade-roles.yaml:45,53` ainda diz 600. O delta modifica o requisito: arquivar antes do PR e conferir as duas linhas.
- A medição de 661 s do ADR-0097 não tem saída gravada em `evidence/`; não a verifiquei.
- `test_scripts_calling_scripts_many_times_stay_fast` (limite de 3 s) falhou na rodada 1 e passou agora, sem mudança em código Python de produção: é instável sob carga. Fora do escopo.
- As cópias em `.claude/agents/` deste worktree (geradas, fora do git) ainda têm 600: valem os 20 min só depois de `aifw claude enable`, como o CHANGELOG avisa.

Resultado: aprovado com ressalvas
