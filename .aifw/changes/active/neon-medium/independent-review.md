# Revisão independente: neon-medium

## Security

Modelo: gemini-4-neon-medium; conversation_id: dab16cf9-7afe-49c2-9b61-02a66b8df65e; 22,5 s, `status: SUCCESS`.

Achados: nenhum. O diff não toca hook, permissão, dependência, autenticação nem segredo; o id novo não tem metacaractere de shell e os invólucros continuam com `--mode plan`.

Ressalva: o médio pode detectar menos falhas sutis; não medido, registrado no design e no ADR-0107.

## QA

Revisor único (eixos Standards e Spec), sobre o commit `b9c5d16` (`git show HEAD`).

### Critérios de aceitação

| Critério | Evidência |
|---|---|
| `aifw.yaml` e os dois templates usam `gemini-4-neon-medium` | `aifw.yaml:24`; `templates/claude/agents/aifw-adversary.md:9` e `:24`; `templates/claude/agents/aifw-security.md:9` e `:36` |
| `gemini-4-neon-high` só resta no ADR-0069, no ADR-0107, no CHANGELOG e em `.aifw/changes/` | `git grep -l gemini-4-neon-high` lista só `docs/decisions/ADR-0069-cascade-new-roles.md`, `docs/decisions/ADR-0107-neon-medium.md`, `CHANGELOG.md`, quatro arquivos desta mudança e uma mudança arquivada |
| `tests_python/test_cascade_new_roles.py` passa | `pytest` desse arquivo junto com `test_review_profile.py`: 95 passed |

### Cenários da spec

- `SCN-ROLES-NEON-DOWN` e `SCN-ROLES-NEON-OK`: inalterados, cobertos por `tests_python/test_cascade_new_roles.py`, que passa.
- `SCN-ROLES-NEON-MEDIUM`: `test_neon_wrappers_keep_the_rules` exige o id novo nos dois invólucros e `test_external_model_is_a_valid_manifest_field` o exige no `aifw.yaml`. A prova é do texto do invólucro, que é onde o padrão vive; não há código Python com o valor.
- O delta mantém o `statement` e os dois cenários vigentes de `REQ-ROLES-NEON-ADVERSARY` e só acrescenta o novo.

### Eixo Spec

Nada faltando, parcial ou fora do escopo. O `effort: high` não mudou, como pedem os non-goals. A linha Status do ADR-0069 aponta o ADR-0107.

### Eixo Standards

Sem violação de padrão documentado. O CHANGELOG traz a entrada em "Alterado" com "Atenção ao atualizar", e o ADR-0107 segue o formato dos demais. Smell (juízo): o id padrão se repete em dois templates e em `docs/claude-code.md`; a repetição é anterior a esta mudança.

### Textos em vigor

Termos procurados no projeto (fora de `changes/archive/`): `gemini-4-neon-high`, `gemini`, `Neon`, `Neon High`, `(High)`, `reasoning high/alto`, `reasoning_effort`, `externalModel`, `ADR-0069`. Conferidos `docs/`, `.aifw/specs/current/`, `templates/`, `tests_python/`, `aifw.yaml`, CHANGELOG não lançado; `python/` não tem ocorrência. Nenhum texto em vigor ficou falso: o que ainda cita o id antigo é o ADR-0069 (emendado nesse ponto) e o registro da própria troca.

### Gates

`aifw validate --change neon-medium`, uma vez, antes deste arquivo existir: saída 2, `blocked`. `manifest`, `project-map`, `context-integrity`, `typecheck`, `lint`, `build`, `secret-scan`, `session-conformance` e `cli-docs` passaram. Só `independent-review` (`not-run`) e o artefato ausente, que este arquivo supre. Sem gate `tests`: a suíte inteira fica para o CI do PR.

### Ressalvas

- A existência do id no `agy models` e a chamada com `status: SUCCESS` estão só afirmadas na proposta e no ADR-0107; não há saída gravada em `evidence/` e eu não as repeti. Com um id inválido, as revisões cairiam no fallback Opus.
- As cópias locais, não versionadas, em `.claude/agents/aifw-adversary.md` e `aifw-security.md` ainda citam o padrão antigo até o `aifw claude enable`. Neste repositório não muda o modelo usado, porque o `aifw.yaml` define o campo.

Resultado: aprovado com ressalvas
