# ADR-0106: Suíte inteira só no CI e QA em paralelo na correção

- Status: accepted
- Date: 2026-12-28
- Impact: L2
- Change: `suite-only-in-ci`, PRAC-78
- Revê em parte: [ADR-0104](ADR-0104-focused-tests-and-tmp-cleanup.md) e [ADR-0073](ADR-0073-parallel-review-round.md)

## Contexto

Medição da PRAC-77, PRs 88 a 95: 16 validações locais com a suíte inteira, cerca de 2h15, mais 1h30 de conversas em fila esperando a vez. Com o PC livre a suíte leva 2min42 com 11 processos e 3min56 com 5; o CI do Windows, uns 5 min. Qualquer mudança depois do `validate`, inclusive trazer a `main`, invalida o relatório e repete a suíte, que o CI do PR roda outra vez. O ruleset da `main` exige `verify` no Windows e no Linux para o merge.

## Decisão

- Gate `tests` ausente do `.aifw/gates.yaml` significa que a suíte inteira é do CI obrigatório do PR. O `aifw-qa` roda em primeiro plano os testes ligados ao diff e o `aifw validate`, sem suíte avulsa, e o `validate` sem esse gate não conta como verificação para o Stop. Gate presente sem comando continua bloqueando.
- Só o repositório do aifw retira o gate. Scaffold, profiles e outros projetos não mudam.
- A rodada 1 da revisão fica como está. Da rodada 2 em diante, o revisor que reprovou e o `aifw-qa` são chamados na mesma mensagem e devolvem as seções na resposta; se o primeiro reprovar de novo, a seção do QA é descartada. A reprovação do próprio QA volta só a ele.
- O `aifw validate --change <id> --write` final é da sessão principal, com o arquivo de revisão completo, porque editar o arquivo invalida o relatório.

## Alternativas recusadas

- Manter a suíte local com menos processos: não acaba com a fila entre conversas.
- Uma opção nova na configuração: a ausência do gate já diz o mesmo.

## Consequências

- Risco aceito: uma falha fora da área testada só aparece no CI, com o PR aberto.
- Quando o primeiro revisor reprova de novo, o trabalho do QA daquela rodada é perdido.

## Reversão

Reverter o commit, `uv tool install --force .` e `aifw claude enable`.
