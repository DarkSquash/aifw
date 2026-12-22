# Revisão independente

A rodada 1 está em `evidence/independent-review-1.md`: o adversário não achou defeito provado, e o Security provou um, corrigido nos commits `8b739c5` e `5fa5633`.

## Security

Modelo: Claude (fallback, Neon indisponível); conversation_id: não se aplica

Rodada 2, só a correção da rodada 1. Achados provados: nenhum.

- Achado 1 da rodada 1 corrigido: todo atributo entra na lista de nomes, também quando a base é chamada ou índice. Os dois casos têm teste, e o arquivo de teste passa (20).
- Ressalva 1 da rodada 1 corrigida para `timeit`, `cProfile`, `runpy` e `.evaluate(`, com teste para cada um.
- As duas mudanças só acrescentam detecção.

Ressalvas:

1. Baixa: a lista de código rodado em string é parcial (`profile.run`, `pdb.run`, `execute_script`, `evaluate_handle`, `add_init_script`). Vista por leitura.
2. Baixa: `f().http.client.X` não casa; caso pouco realista.
3. Pontuação em `docs/claude-code.md` e no ADR-0083.
4. Seguem abertas da rodada 1: o tempo do hook com script perto de 1 MB e a conferência de vulnerabilidades de `pytest-xdist` e `execnet`.
