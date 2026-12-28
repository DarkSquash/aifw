# Comparação das decisões com a main

Feita em 28/12/2026. O hook da `main` (2ee4d0c) e o desta mudança avaliaram os mesmos comandos num projeto com a política do scaffold e `github` na allowlist, como sessão principal (`evaluate`) e como revisor (`reviewer_change`).

| Comandos | Total | Decisão da sessão mudou | Decisão do revisor mudou |
| --- | --- | --- | --- |
| Rodados no histórico deste repositório, com menos de 300 caracteres | 5.670 | 0 | 1, mais rígida |
| Que o hook barrou ou perguntou no histórico | 872 | 0 | 0 |
| Textos dos testes do hook na `main` | 1.923 | 0 | 15, mais rígidas |

Nenhuma decisão ficou mais livre e nenhum comando deu erro. As 16 mudanças do revisor são `git config <chave que roda programa>`, `git -c <chave> commit` e `git -c <chave> fetch`: antes contavam como código ilegível, que o revisor pode rodar; agora valem as regras do git.

Os casos da brecha (`PAGER=x gh pr merge 1`, `git -c core.hooksPath=x push origin main` e afins) não estavam em nenhum dos três grupos. Estão em `test_a_setting_on_the_line_does_not_hide_the_action`, em `tests_python/test_hooks.py`.

Limites: o histórico é só deste repositório, os comandos rodaram sem os arquivos e as branches de cada momento, e a política de comparação tem `opaqueCode: allow`. Com `ask`, a mudança deixa de pedir de propósito.

Depois da correção de `env -S` (rodada 2 da revisão), a comparação foi repetida nos dois grupos do histórico, 6.542 comandos, com o mesmo resultado. Ela não foi refeita depois que a marca de `env -S` voltou a ser a da `main` (rodada 3): na rodada 4 o adversário comparou 2.721 comandos, com uma só decisão mais livre, `PAGER=x env -iS ''` antes de um `rm` no núcleo fixo, que não é erro plausível de agente.
