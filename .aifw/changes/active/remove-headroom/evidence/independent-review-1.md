# Revisão independente — rodada 1

## Security

Modelo: gemini-4-neon-high; conversation_id: 9c184f5e-5568-453a-bdfa-68df52c0e9e2

Achados: nenhum provado. O diff remove a sonda HTTP para `127.0.0.1:8787/health` e a escrita e remoção de `.claude/settings.local.json`; o hook e `.aifw/permissions.yaml` não mudam.

Ressalvas:

1. Chaves residuais sem limpeza nem aviso (baixa): um projeto habilitado por versão anterior pode manter `ANTHROPIC_BASE_URL=http://127.0.0.1:8787`; se o `claude` do terminal a usar, outro processo local na porta 8787 recebe o tráfego. A exposição já existia, exige atacante local, e a falta de migração é decisão do ADR-0086. A limpeza é manual.
2. Nenhum `settings.local.json` da raiz do aifw e das worktrees contém o endereço. Projetos fora do repositório aifw não foram conferidos pelo revisor.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: f0e21f3d-e2f2-4303-a0a7-28a910f6f11e

Achado 1 (provado, baixa): o critério "`git grep -i headroom` só acha histórico: ADRs, CHANGELOG e mudanças" (`proposal.md:21`) não é cumprido, porque `tests_python/test_structure_commands.py:136-138` cita `--headroom` no teste que prova a rejeição da opção. Sem defeito funcional. Correção sugerida: abrir a exceção no critério.

Ressalvas: a docstring de `disable_project` e o `HOW_TO_USE.md` não citam `settings.local.json` entre os intocados; o `SCN-HOOK-DISABLE` é testado sem as chaves antigas, o que basta; `evidence/tests.txt` não registra `aifw validate`.

Resultado: reprovado
