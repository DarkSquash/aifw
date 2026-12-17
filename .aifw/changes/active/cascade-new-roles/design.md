# Design — Novos papéis da cascata: Merger, Security, Adversary no Neon, Tester

## Context

Hoje a cascata tem explorer, quick, executor, adversary (Opus) e qa (Sonnet). O adversário e o QA são Claude revisando Claude. O `aifw-qa` não tem navegador. O merge é sempre do usuário (regra do projeto e hook). O Gemini 4 Neon (`gemini-4-neon`, lançado em 18/11/2026, ai.google.dev/gemini-api/docs/models) roda pela conta do usuário no Antigravity; o Antigravity CLI (`agy`) tem modo headless (`agy -p`, `--model`, `--mode plan`, `--output-format json`; antigravity.google/docs/cli/headless) usando as credenciais em cache.

## Approach

- **Invólucro Neon.** `aifw-adversary` e `aifw-security` continuam subagentes do Claude Code (o hook e a cascata já os conhecem), mas o corpo manda chamar o `agy` em modo plano (só leitura), com o prompt do papel, e transcrever a resposta. O id do modelo fica em `aifw.yaml` (`review.externalModel`, padrão o id do Neon que `agy models` mostrar), para trocar sem mexer nos agentes.
- **Ordem da revisão (CRITICAL):** security (se gatilho) → adversary → tester (se UI) → qa. Cada um escreve sua seção no `independent-review.md`; só o qa escreve o `Resultado:` final de aprovação; qualquer anterior reprova com achado provado.
- **Escopo do Security:** revisão de segurança do código, back e front, com checklist no prompt (OWASP Top 10 e ASVS como referência): auth e sessão, autorização, entrada e injeção, XSS, CSRF, CORS, cookies, armazenamento de tokens, exposição de dados, segredos, dependências, e no AIFW o hook.
- **Gatilho do Security:** nível CRITICAL, ou diff em código sensível por caminho ou conteúdo (auth, login, session, token, password, cookie, form, input, api, route, controller, sql, query, crypto, secret, http/fetch, `python/aifw/hooks.py`, `.aifw/permissions.yaml`); lista em `assessment.py`.
- **Tester:** sem campo novo de configuração; usa a skill `run` para subir o app ou o comando do brief. Prints em `evidence/screens/`.
- **Hook:** `REVIEWERS` e `FREE_AGENTS` ganham `aifw-security` e `aifw-tester`; o tester pode escrever em `evidence/screens/`; `agy -p ... --mode plan` é classificado como leitura externa.
- **Merger:** fora do repositório, agente da Multica com instruções versionadas em `docs/merger.md`. Trabalha só via `gh` no remoto (sem checkout com o hook), lê `change.yaml` do PR para o nível e usa `gh pr merge --squash` (commit assinado pelo GitHub). A skill passa a mandar, depois do PR, atribuir a issue ao Merger. A regra "merge é do usuário" muda para "merge é do Merger, exceto L3 CRITICAL" a partir do merge deste PR.

## Decisions

- Neon via `agy` (conta Antigravity do usuário), não API key: pedido do usuário.
- Merger em Opus (recomendado; Fable se o usuário preferir).
- Ver ADR-0069.

## Risks and rollback

- `agy` fora do ar ou sem login: fallback para o adversário Claude (`model: opus`); security cai para o adversário Claude com o foco de segurança.
- Merger mergeando algo errado: squash é revertível com `git revert`; L3 CRITICAL nunca passa por ele. Rollback total: desatribuir o agente na Multica e voltar a regra do projeto.
- Rollback do código: reverter o PR; os agentes antigos voltam com `aifw claude enable`.
