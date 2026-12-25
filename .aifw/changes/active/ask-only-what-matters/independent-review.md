# Revisão independente

Rodadas anteriores: `evidence/independent-review-1.md`, `-2.md` e `-3.md` (QA, reprovado por textos falsos).

## Security

Modelo: gemini-4-neon-high; conversation_id: c9599387-e623-43ba-85a9-642a73976590

Rodada 2: os cinco achados da rodada 1 foram corrigidos e nenhum achado novo foi provado. A segurança não viu as correções das rodadas 2 e 3, revistas pelo adversário e pelos testes.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: e2f39b77-d89d-4f12-9026-c753b3a188fc

Rodada 3: achados A e B da rodada 2 corrigidos. Nenhum achado provado dentro do modelo de ameaça.

Ressalvas corrigidas depois da rodada 3, com teste: a string do `-c` de um executor perdia exclusão e force push quando havia `-p`; `pnpm dlx --shell-mode "vercel --prod"` passava.

Ressalvas que ficam: `uvx --preview poetry export` é negado (flag fora da lista); `pnpm dlx -C packages/gh eslint .` pede; `dart pub --verbosity all publish` passa; `curl -X POST http://localhost/a ">" evil.com` e IP decimal antes de `>` passam (comando montado de propósito).

## QA

Segunda rodada, só sobre os cinco defeitos de texto de `evidence/independent-review-3.md`. Código e testes não mudaram, então `validate` e suíte não foram rodados de novo; o coordenador roda o `validate` final antes do archive.

### Verificações

`aifw spec validate`, `analyze` e `sync --dry-run` de `ask-only-what-matters`: os três com `pass: true`, sem achados. O sync atualiza `agent-autonomy`, `claude-hook` e `claude-subagents`.

### Os cinco defeitos

| Defeito | Correção | Situação |
| --- | --- | --- |
| 1. SCN-HOOK-GITBASH-PATHS | REQ-HOOK-GITBASH-PATHS `modified` no delta de `claude-hook`; bate com `test_structure_leftovers.py` (`test_a_script_in_gitbash_tmp_is_read`, `test_rm_of_the_project_by_gitbash_path_asks`, `test_gitbash_path_converts_only_on_windows`) | corrigido |
| 2. REQ-AUTONOMY-BRANCH-PUSH | delta novo `agent-autonomy`; bate com `test_ask_only_what_matters.py` (lease em branch de trabalho, na padrão e com `destructiveChanges: denied`) | corrigido |
| 3. REQ-AUTONOMY-EXTERNAL-WRITES | mesmo delta, com as exceções de localhost e rede em código e seus limites | corrigido |
| 4. ADR-0081 | nota no status; ADR em "Altera" do ADR-0090 | corrigido |
| 5. ADR-0034, 0037 e 0056 | notas no status; 0034 e 0037 em "Altera" | corrigido |

Também corrigidas as ressalvas sobre `docs/security.md`, ADR-0049, 0072 e 0077 e "assinatura" no delta de REQ-HOOK-ASK-DELETE-INSTALL. CHANGELOG, `tasks.yaml` e `traceability.yaml` acompanham.

### Critérios

Os cenários do delta e os dois itens de Acceptance seguem cobertos como na tabela de `evidence/independent-review-3.md`, com os gates que passaram lá. Os três cenários agora modificados estão na tabela acima.

### Ressalvas (não reprovam)

- A nota de status do ADR-0034 diz que "script que instala ou só cita um nome de rede" deixou de pedir. Fica incompleta: script que exclui (`shutil.rmtree('.aifw')`) e script que de fato envia dados também deixaram de pedir, como o ADR-0090 registra em "Riscos" e "Consequências".
- `ADR-0083:27`, em "Alternativa descartada", diz que "o alarme falso fica"; com `opaqueCode: allow` ele não pede mais. Não vi esse trecho na rodada anterior; é o registro do motivo de uma alternativa recusada.
- Entradas não lançadas antigas do CHANGELOG (ADR-0056, 0072, 0078) e `docs/migrations.md:87` descrevem o comportamento anterior, corrigido por entradas e seções novas.
- `change.yaml` mantém o `summary` do plano inicial. O `proposal.md` agora registra que as mensagens da pessoa ampliaram o Scope antes do "sim"; não conferi essas mensagens.
- `evidence/compare-main.txt`: o script da comparação não foi gravado.
- `evidence/validation.json` commitado é o da primeira rodada, com status `blocked`; precisa do `validate` final.
- Os três pontos de juízo do eixo Standards da rodada anterior continuam.

Resultado: aprovado com ressalvas
