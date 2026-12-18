# Proposal — Novos papéis da cascata: Merger, Security, Adversary no Neon, Tester

Issues: PRAC (Multica, projeto AIFW), uma por papel.

## Intent

Trocar a revisão de "Claude revisando Claude" por um segundo modelo (Gemini 4 Neon) nos papéis de ataque, acrescentar QA visual de verdade e tirar do usuário o merge rotineiro, mantendo com ele só o L3 CRITICAL.

## Scope

1. **Adversary no Neon.** O `aifw-adversary` vira um invólucro fino (Sonnet) que monta o pacote (diff, spec, critérios) e chama `agy -p --model <Neon> --mode plan --output-format json`, grava a resposta no `independent-review.md` e mantém as regras atuais (ônus da prova, `Resultado: reprovado` só com cenário concreto). Sem `agy` ou sem login, devolve "Neon indisponível" e o orquestrador chama o adversário de novo com `model: opus` (subir é permitido).
2. **Security (novo, Neon).** Subagente `aifw-security`, mesmo invólucro, que revisa a segurança do código do projeto, no back e no front: autenticação e sessão (login, tokens, senhas, recuperação de conta), autorização e controle de acesso, validação de entrada e injeção (SQL, comando, XSS), CSRF, CORS, exposição de dados e segredos, dependências, e no AIFW o próprio hook. Ex.: numa tela de login, confere do formulário à API (força bruta sem limite, mensagem que revela se o e-mail existe, token em localStorage, senha sem hash forte, cookie sem HttpOnly/Secure/SameSite). Roda antes do adversário quando o nível é CRITICAL ou o diff toca código sensível: auth, sessão, formulários e entrada de usuário, rotas de API, acesso a dados, segredos, rede, hook ou permissões. Escreve a seção `## Security`; achado provado reprova.
3. **Tester (novo).** Subagente `aifw-tester` (Sonnet) de QA visual: quando o diff mexe em UI, sobe o app (skill `run`, ou o comando que o brief der), exercita telas e botões com a skill `playwright-cli`, salva prints em `evidence/screens/` e escreve `## Tester`. Roda depois do adversário e antes do `aifw-qa`; sem UI no diff, não roda.
4. **Merger (Multica).** Agente novo no workspace praction, runtime local do Claude Code no plano do usuário, modelo Opus. Recebe a issue quando o PR é aberto, lê o PR e a spec, decide se a mudança faz sentido para o projeto, comenta o porquê (aprova ou recusa) no PR e na issue e, aprovando, faz `gh pr merge --squash`. Quando o PR tem merge de `origin/main` feito pelo Craude, lê o comentário dele, o diff do commit de merge e os testes contra os checks antes de decidir. Nunca mergeia L3 CRITICAL: devolve ao usuário.
5. Hook, skill `aifw-workflow`, `assessment.py`, `claude.py`, docs, CHANGELOG e ADR-0069 refletem os papéis novos.

## Non-goals

- Trocar o modelo do executor ou do QA.
- Merger com push direto, rebase local ou merge em L3 CRITICAL.
- Defender contra agente decidido a forjar aprovação (ADR-0034, ADR-0037).

## Acceptance

- Sem `agy`, o adversário devolve "Neon indisponível" sem `Resultado:` e o fluxo segue com o adversário Claude.
- `aifw-security` roda só nos gatilhos; fora deles o avaliador não o pede.
- `aifw-tester` grava ao menos um print por tela exercitada; sem UI no diff, não é chamado.
- O hook trata `aifw-security` e `aifw-tester` como revisores (só escrevem o arquivo de revisão e `evidence/screens/`), e o `agy` em `--mode plan` conta como leitura.
- Com o `agy` real e logado, o comando do `aifw-adversary` com o modelo padrão devolve `status` `SUCCESS` e `conversation_id` e lê o pacote fora do projeto em `--mode plan` (`evidence/neon-live.txt`).
- Suíte e `aifw validate --change cascade-new-roles` verdes.

## Verificação após a entrada em vigor

Estes critérios dependem do `agy` instalado e logado e do agente Merger criado na Multica, que não existem antes do merge. Ficam `planned` na rastreabilidade até rodarem de verdade; quem roda e onde está em `migration.md`.

- Num diff de tela de login de teste com uma falha plantada no back (senha sem hash) e outra no front (token em localStorage), o `aifw-security` reprova apontando as duas.
- O Merger mergeia um PR L2 de teste com comentário de porquê e recusa um L3 CRITICAL; o commit na main fica assinado (squash do GitHub).
