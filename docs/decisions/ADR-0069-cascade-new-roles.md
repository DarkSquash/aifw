# ADR-0069: Novos papéis da cascata: Security e Adversary no Neon, Tester e Merger

- Status: accepted; a ordem do item 6 foi revista pelo [ADR-0073](ADR-0073-parallel-review-round.md); a devolução da issue ao Merger foi acrescentada pelo [ADR-0085](ADR-0085-merger-comes-back.md); quem resolve o conflito foi revisto pelo [ADR-0087](ADR-0087-session-resolves-conflict.md); o agente de conflitos saiu pelo [ADR-0098](ADR-0098-remove-conflict-agent.md); o modelo padrão do item 4 foi revisto pelo [ADR-0107](ADR-0107-neon-medium.md)
- Date: 2026-12-17
- Impact: L3
- Change: `cascade-new-roles`

## Contexto

A revisão independente era Claude revisando Claude (`aifw-adversary` em Opus, `aifw-qa` em Sonnet). Ninguém revisava a segurança do código do produto como papel próprio, o `aifw-qa` não tinha navegador, e todo merge era do usuário. O Gemini 4 Neon (`gemini-4-neon-high`) roda pela conta do usuário no Antigravity, cujo CLI (`agy`) tem modo headless (`agy -p`, `--model`, `--mode plan`, `--output-format json`) com as credenciais em cache.

## Decisão

1. `aifw-adversary` vira um invólucro em Sonnet (esforço high): monta o pacote (só diff, spec e critérios) num arquivo temporário fora do projeto, chama `agy -p ... --model <review.externalModel> --mode plan --output-format json`, confere a prova de cada achado e escreve `## Adversário` com modelo e `conversation_id`. As regras de antes valem (ônus da prova, `Resultado: reprovado` só com cenário concreto, sem `Resultado` sem achado).
2. `aifw-security` (novo, mesma forma) revisa a segurança do código no back e no front com um checklist baseado em OWASP Top 10 e ASVS (auth e sessão, autorização, injeção, XSS, CSRF, CORS, cookies, tokens, exposição de dados, segredos, dependências e, no AIFW, o hook) e escreve `## Security`.
3. Sem `agy`, sem login ou com `status` diferente de `SUCCESS`, o invólucro devolve `Neon indisponível` sem `Resultado:`; o orquestrador chama o mesmo subagente de novo com `model: opus` e a instrução "revise você mesmo".
4. `spec.review.externalModel` no `aifw.yaml` (padrão `gemini-4-neon-high`, o id de "Gemini 4 Neon (High)" listado por `agy models` no Antigravity CLI 1.6.0, validado pelo schema do manifesto) guarda o id do modelo, porque o id no Antigravity pode diferir do da API.
5. `aifw-tester` (novo, Sonnet, high) sobe o app (skill `run` ou comando do brief), exercita as telas com a skill `playwright-cli`, grava prints em `evidence/screens/` e escreve `## Tester`; reprova só com print e passo que falha.
6. Gatilhos no `assessment.py`: o `aifw-security` entra no contexto do avaliador no nível CRITICAL ou com diff em código sensível (por caminho ou pelas linhas acrescentadas; docs não contam); o `aifw-tester`, com UI no diff. Ordem: security, adversary, tester, qa.
7. Hook: `aifw-security` e `aifw-tester` são revisores e ficam fora do guarda de delegação; o tester também escreve em `evidence/screens/` da mudança; `agy -p` com `--mode plan` é leitura externa e o `agy` sem ele é escrita, negada a revisor.
8. Merger: agente da Multica em Opus no plano do usuário, com instruções em `docs/merger.md`. Trabalha só com `gh` no remoto, lê o nível no `change.yaml` que o PR toca (em `active/` ou `archive/`) ou, sem ele, na linha `AIFW: <complexidade> <nível>` do corpo do PR, e sem nenhum dos dois não mergeia; exige checks verdes, comenta o porquê no PR e na issue e mergeia só com `gh pr merge --squash` (commit assinado pelo GitHub). L3 CRITICAL volta ao usuário. A skill manda atribuir a issue ao Merger depois de abrir o PR.
9. Merger revisa a resolução de conflitos do Craude (comentário dele, diff do commit de merge, testes contra os checks) antes de mergear e, discordando, devolve ao usuário. Com o PR em conflito, o Merger não recusa: comenta que aguarda o Craude e mantém a issue; o Craude resolve e devolve a issue ao Merger, que recomeça a análise (fluxo Merger → Craude → Merger). Usa usa as skills `code-review` em todo PR, `differential-review` com diff de auth, segredos, rede, hook ou permissões, e `sharp-edges` com API, configuração ou default novos ou mudados.

## Alternativas descartadas

- Neon por chave de API: o usuário pediu a conta do Antigravity, sem chave a gerir.
- Um subagente novo para o fallback: o mesmo subagente com `model: opus` reusa o prompt e o hook.
- Merger com checkout local: o hook e a assinatura local do commit ficariam no caminho; o squash do GitHub assina o commit.

## Consequências

- Diff, spec e critérios saem para o Google pelo `agy` quando os invólucros rodam; segredos continuam negados pelo hook. Projetos `confidential` ou `restricted` têm a leitura externa negada e caem no fallback Claude.
- O gatilho de segurança por conteúdo é amplo (palavras como token, password, fetch): prefere chamar o security demais a deixar passar.
- A regra "merge é do usuário" vira "merge é do Merger, exceto L3 CRITICAL" quando este PR entra e o agente existe na Multica.

## Rollback

Reverter o PR e rodar `aifw claude enable`; desatribuir o Merger na Multica.
