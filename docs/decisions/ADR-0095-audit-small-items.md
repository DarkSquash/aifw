# ADR-0095: Ajustes pequenos da auditoria

- Status: accepted
- Date: 2026-12-25
- Impact: L2
- Change: `audit-small-items`, PRAC-61
- Emenda: ADR-0074 (o que aprova um plano) e ADR-0075 (`adopt status` da adoção aprovada)

## Contexto

Itens 9, 10, 12 e 13 da auditoria PRAC-50: "aprovo o plano", "pode prosseguir" e "sim 👍" não aprovavam e derrubavam o pedido; uma mudança L2 fechava sem o "sim" registrado e o `validate` não avisava; a adoção aprovada vencia a cada ADR ou documento novo; `impasse attempt` aceitava evidência inexistente, `runs show` de sessão inexistente saía como aprovado e duas avaliações gravadas juntas recebiam o mesmo número.

## Decisão

- `aprovo`, `aprovado` e `aprovada` aceitam o complemento "o plano", "a mudança" ou "tudo"; `pode` aceita `prosseguir` e `continuar`; 👍, 👌 e ✅ contam como cortesia, que nunca aprova sozinha. A regra da resposta inteira não muda.
- `validate --change` de L2 sem aprovação válida traz um aviso `human-approval` em `audit`. Não bloqueia (ADR-0037).
- Adoção aprovada com fatos novos fica `current`, com `added` e `removed`; o digest do catálogo é conferido antes e continua podendo dar `invalid`. Adoção não aprovada segue `stale`.
- No aifw, `.aifw/adoption/discovery.json` voltou à versão aprovada.
- A evidência de `impasse attempt` e `revalidate` precisa ser arquivo do projeto; `runs show --session` de sessão inexistente falha; o id do avaliador é calculado e gravado sob a mesma trava.

## Riscos

- Mais frases aprovam um plano; a regra da resposta inteira, o "?" e as ressalvas continuam derrubando o pedido.
- Uma adoção desatualizada deixa de cobrar nova análise; o `adopt status` continua mostrando a diferença.

## Limites

- Emoji colado à palavra ("sim👍"), dois emojis colados ("sim 👍👍") e outros emojis não aprovam.
- Sem a trava em cerca de 1 s, a gravação comum segue mesmo assim; no Windows, a leitura do id do avaliador falha no byte travado e a avaliação não é gravada, como antes já acontecia na leitura (o hook segue sem o avaliador). Com o log ainda vazio, no Windows nenhuma gravação passa pela trava de outro processo.

## Reversão

`git revert` do commit de squash, `uv tool install --force .` e `aifw claude enable`. Nenhum dado é migrado.
