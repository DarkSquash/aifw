# ADR-0053: Veredito do avaliador em toda tarefa e na delegação

- Status: aceita
- Complementa: ADR-0037, ADR-0048, ADR-0051
- Emenda: a ADR-0074 revê o item 2 ("o último vence"): no hook de pedidos o veredito só sobe dentro da sessão; `aifw change assess` continua substituindo.

## Contexto

Numa thread do Claude Projects, a sessão principal se classificou como L1 FAST e delegou ao `aifw-quick` sem veredito do avaliador; rodado depois, o avaliador disse L1 SAFE. A tarefa chegou como relay do coordenador. O hook só lê um relay quando há pedido de aprovação pendente (o horário do pedido filtra citações antigas, ADR-0048); fora disso o prompt cai no filtro de mensagem automática e não é avaliado. E nada ligava o veredito à chamada `Agent`: a cascata dependia só da disciplina do agente.

## Decisão

1. Para avaliar (nunca para aprovar), o hook extrai a tarefa de um envelope: a mensagem humana do wake; num relay do coordenador, as mensagens `<cited author="user">` e a `<note>`, sem `<session-context>`, haja ou não pedido pendente.
2. O veredito de cada sessão fica em `.aifw/runs/verdicts/<sessão>.json`, gravado pelo hook de pedidos ou por qualquer `aifw change assess` rodado pela sessão principal (falha ou `status: unavailable` gravam `unavailable`; sucesso sem JSON, como `--help`, não muda nada; só conta o próprio comando no início da linha, não um `grep` ou mensagem de commit que o cite). O último vence.
3. Com o recurso `tasks` ligado, o PreToolUse nega uma chamada `Agent` da sessão principal a um subagente que executa quando a sessão não tem veredito (a negação diz para rodar `aifw change assess --task "..." --diff`) ou quando o executor fica abaixo da cascata do veredito: `aifw-quick` (1) < `aifw-executor` (2) < `model: opus` (3); o `model` passado vale sobre o tipo. FAST fora de L3 exige 1, L3 CRITICAL exige 3, o resto exige 2. Subir é permitido.
4. Não são barrados: revisores e busca (`aifw-explorer`, `aifw-qa`, `aifw-adversary`, `Explore`), chamadas feitas por subagentes, tipos sem nível conhecido e sem `model` (herdam o modelo da sessão) e o avaliador indisponível ou bloqueado (sem veredito, só nega quando o avaliador pode responder: modo, recurso, allowlist, classificação e chave).
5. Um wake cujo `sent-at` é anterior ao pedido de aprovação não aprova nem cancela o pedido: é uma mensagem atrasada, enviada antes de a pessoa ver o plano.

## Consequências

- Toda tarefa que chega por thread do Projects recebe veredito, e a delegação abaixo dele não passa.
- Uma sessão aberta antes da atualização é negada na primeira delegação até rodar `aifw change assess`.
- Um prompt curto (menos de 5 palavras) segue sem avaliação e usa o último veredito da sessão.
- Como o resto do hook, é guarda contra erro, não contra agente que falsifica (ADR-0034).

## Rollback

Reverter a mudança.
