# Medidas da TASK-SHARED-REPOS

`test_verification.py` e `test_hook_protections.py`, Windows, Python 3.14, `-n 5`, 2026-12-28. Base: fixtures antigas, já com a TASK-VERIFY-GATE.

| Medida | Casos | Tempo |
|---|---|---|
| Base, `-n 5` | 583 passando | 121,25 s |
| Fixtures por módulo, `-n 5` | 583 passando | 45,04 s (37% da base) |
| `test_hook_protections.py`, `-n 0` | 463 passando | 50,18 s |

Outro executor editava a worktree durante as medidas.

Medição do QA, `-n 5`: contra a `main`, 575 passando em 114,69 s; na branch, 590 em 48,26 s.
