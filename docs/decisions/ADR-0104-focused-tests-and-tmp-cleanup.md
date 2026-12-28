# ADR-0104: Testes localizados na implementação e pasta temporária apagada por teste

- Status: accepted; a suíte no `validate` final foi revista pelo [ADR-0106](ADR-0106-suite-only-in-ci.md)
- Date: 2026-12-27
- Impact: L1
- Change: PRAC-75

## Contexto

Cada suíte inteira deixava cerca de 46 mil arquivos em `%TEMP%\pytest-of-<usuário>`, quase tudo de repositórios git criados pelos testes. O pytest 9.1+ guarda as 3 últimas execuções e apaga as antigas no `pytest_sessionfinish` de uma execução seguinte: um teste de 3 s levou 181 s. Nos 17 PRs medidos, 245 de 431 min de suíte inteira foram gastos além de duas execuções por PR.

## Decisão

- O `tests_python/conftest.py` esvazia, ao terminar, o `tmp_path` de cada teste que não falhou, inclusive arquivos somente leitura. A pasta fica vazia, para o pytest não dar o mesmo caminho a outro teste (há caches por caminho); a de um teste que falhou mantém o conteúdo.
- Na implementação e em cada correção rodam só os testes ligados à mudança (os alterados e os que cobrem o que mudou, achados com Grep). A suíte inteira roda no gate `tests` do `aifw validate` final, de novo se o código mudar depois dele, e no CI do PR. Nas classes sem `aifw-qa`, a sessão principal roda o `validate`. Mudança na configuração ou base comum dos testes permite a suíte inteira uma vez na implementação.

## Alternativas recusadas

- `tmp_path_retention_policy = "failed"`: no Windows, o `rmtree(ignore_errors=True)` do pytest deixa os objetos do git, somente leitura (sobraram 22.883 arquivos). Apagar o conteúdo por teste, tirando o somente leitura, deixou 1.548 num ensaio e eliminou a pausa.
- Seleção automática de testes pela cadeia de imports: nas mudanças do hook pega de 58 a 70 dos 70 arquivos.

## Consequências

- Risco aceito: um defeito fora da área testada só aparece no fim, no `validate` ou no CI.
- Custo medido da limpeza: em 289 testes pesados em git, 1,9% do tempo, e sobraram 213 arquivos.
- As pastas de sessão (`tmp_path_factory`) continuam com a retenção do pytest.
- A regra é instrução lida pelos agentes; o hook não a cobra.

## Reversão

Reverter o commit, `uv tool install --force .` e `aifw claude enable`.
