# ADR-0074: Confiabilidade do hook e da aprovação (auditoria geral, etapa 1)

- Status: accepted
- Date: 2026-12-18
- Impact: L3
- Change: `audit-hook-reliability`, PRAC-21
- Emenda: o [ADR-0089](ADR-0089-reliable-verification.md) restringiu o que conta como verificação (teste em segundo plano não conta) e deixou de cobrar o código igual ao da branch padrão remota.
- Emenda: o [ADR-0095](ADR-0095-audit-small-items.md) ampliou o item 2 (complementos "o plano", "a mudança" e "tudo", "pode prosseguir", "pode continuar" e os emojis 👍 👌 ✅ como cortesia) e resolveu o limite do id repetido no log do avaliador.

## Contexto

A auditoria geral de 2026-12-18 leu o código inteiro de sete áreas (hook, segurança, avaliador, specs e gates, CLI, adoção, Windows), os logs reais de uso e os docs. Provou, com reprodução, falhas de três tipos no caminho de toda sessão:

- o hook desliga em silêncio: exceção engolida, linha ruim no log, commit depois dos testes ou compact fazem o Stop não bloquear;
- o hook grava o que a pessoa não decidiu: "ok, cancela isso" aprova o plano; a mensagem seguinte ou uma falha passageira rebaixam o veredito do avaliador;
- o hook nega trabalho legítimo: núcleo fixo casado por pedaço de nome e regra de aprovação casada por palavra solta.

No Windows a saída do hook sai em cp1252 e chega quebrada ao Claude.

## Decisão

1. Veredito do avaliador só sobe dentro da sessão. Revê o item 2 do [ADR-0053](ADR-0053-delegation-verdict.md) ("o último vence"): o hook de pedidos fica com o maior valor de cada eixo (complexidade e nível), e o avaliador indisponível não apaga um veredito gravado. `aifw change assess` rodado pela sessão continua substituindo o veredito, e sessão nova começa sem veredito. A mensagem que aprova um plano não é avaliada.
2. A resposta da pessoa só aprova o plano quando é inteira de aprovação: cortesia opcional, palavra de aprovação e complemento conhecido. "?" nunca aprova; o rótulo do card "Sim, aprovar ..." aprova, salvo quando o resto segura algo ("mas", "espera", "só depois", "não", "cancela"). Qualquer outro texto não aprova e derruba o pedido. Estreita a regra do [ADR-0037](ADR-0037-agent-autonomy.md), que olhava o começo da resposta e uma lista de palavras de espera.
3. Falha de handler: no PreToolUse vira pedido de confirmação com o erro; nos outros eventos fica no log da sessão como `HookError`. A saída do hook é UTF-8 em qualquer sistema.
4. Modelo que o ranking não conhece conta como topo, e `fable` fica acima de `opus`. Os textos do avaliador, do hook, da skill e dos subagentes chamam o orquestrador de "agente principal", sem nomear o modelo. Emenda a tabela do [ADR-0048](ADR-0048-classification-and-five-roles.md).
5. Os logs JSONL são gravados sob trava de arquivo e lidos pulando a linha que não é JSON. Toda chamada do git passa por um helper único, em UTF-8 e com listas separadas por NUL.
6. A ferramenta `Monitor` passa pelas regras de shell do Bash e entra no matcher do PreToolUse.
7. As correções de falso bloqueio só estreitam casamentos frouxos. Nenhuma lista de nomes nova entra; o modelo de ameaça continua o do [ADR-0034](ADR-0034-hook-indirect-code.md) e do ADR-0037: erro do agente, não agente malicioso.

## Consequências

- Uma resposta como "sim, e também faça X" não aprova mais; o agente pergunta de novo.
- Uma sessão longa fica no nível mais alto que já recebeu até a pessoa rodar `aifw change assess` ou abrir outra.
- Projetos já habilitados precisam rodar `aifw claude enable` de novo para o matcher incluir `Monitor`; `aifw claude check` avisa.
- O Stop passa a bloquear em casos que antes passavam (commit depois dos testes, compact, projeto em subpasta).
- Dois casos aprovavam e deixaram de aprovar de propósito: "Aprovo, só adiciona mais uma coisa" e "Aprovado, não esqueça de rodar os testes".

Limites conhecidos:

- `cp` a partir de `.aifw/runs/` continua negado.
- O PostToolUse não registra os comandos do `Monitor`.
- O `redact` mais largo pode apagar um valor inofensivo enviado ao avaliador.
- Dois `store` simultâneos do avaliador ainda podem repetir um id.
- O timeout de 4 s do avaliador vale por espera de socket, não pela resposta inteira.

## Reversão

Reverter o commit. Não há migração de dados.
