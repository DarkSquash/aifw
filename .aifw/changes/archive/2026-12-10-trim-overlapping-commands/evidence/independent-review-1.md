# Revisão independente — trim-overlapping-commands

## Adversário

### Escopo revisado

Diff `pra8.diff` (cli.py, gates.py, verify_wheel.py, testes e fixtures, skill e cópia, catálogo, docs, CHANGELOG, migrações, ADR-0057, remoção de `instructions.py` e `templates/context/project-instructions.md`) contra `proposal.md` (Scope e Acceptance), `design.md` e `specs/context-intelligence.delta.yaml`. Experimentos num projeto temporário criado por `aifw init` fora do repositório (teste pytest em scratchpad).

### O que resistiu

- Gate antigo: `gates.yaml` com `instructions-integrity` (`enforcement: hard`, L1–L3) faz `aifw validate --level L1 --json` sair 2, `status: blocked`, com o gate em `blockers` (`status: not-run`, "No command is configured"). Não passa em silêncio (proposal.md, Acceptance, item 2).
- `aifw audit` e `aifw instructions check` saem 1 com `invalid choice`; `--help` não lista nenhum dos dois. `doctor --json` sai 0 (`healthy: true`), `claude projects` sai 0 e imprime o texto, `map check` sai 0 (Acceptance, item 1).
- `ruff check` passa; `ruff format --check` passa (63 arquivos); `map check` e `resolve check` no repositório dão `current: true`.
- Empacotamento: `MANIFEST.in` usa `recursive-include templates *` e `setup.py` copia `templates` inteiro; sem referência ao arquivo apagado. `verify_wheel.py` sem as linhas de instructions. Fixtures sem `audit`/`instructions`.
- Catálogo sem `component:agent-instructions`; sem import restante de `aifw.instructions`.

### Achados

1. `spec analyze` da própria mudança falha: o requisito removido não está ligado a nenhuma tarefa.
   - Spec: `design.md`, Approach 8 ("a remoção de `REQ-CONTEXT-INSTRUCTIONS` pelo delta"); `proposal.md`, Scope ("o requisito `REQ-CONTEXT-INSTRUCTIONS`").
   - Arquivo: `.aifw/changes/active/trim-overlapping-commands/tasks.yaml`, todas as tarefas com `requirementIds: []`.
   - Cenário: `aifw spec analyze trim-overlapping-commands --json` retorna `pass: false`, exit 2, finding `ORPHAN_REQUIREMENT` (severity `error`) para `REQ-CONTEXT-INSTRUCTIONS`. `analyze_change` (`python/aifw/specs.py:229-230`) conta os requisitos removidos, e `spec status ... ready` (`specs.py:525-532`) recusa a mudança com erros de traceability. Sem `ready` não há archive, e o requisito continua em `.aifw/specs/current/context-intelligence.yaml:29`. O precedente (`2026-12-02-ask-only-delete-install/tasks.yaml:22`, `2026-10-23-agent-autonomy/tasks.yaml:43-45`) liga o requisito removido a uma tarefa.
   - Severidade: média (bloqueia o fechamento da mudança; a correção é pôr `REQ-CONTEXT-INSTRUCTIONS` em `requirementIds` de `TASK-CODE`).

2. Docs ainda apresentam `audit` como comando.
   - Spec: `proposal.md`, Scope, item 1 ("Remover o comando `audit` da CLI e das docs").
   - Arquivos: `docs/cli.md:10` (linha da tabela de comandos: "`audit` | discovery e drift somente leitura") e `docs/cli.md:57` ("audit/check ... não escrevem"); `HOW_TO_USE.md:184` (fluxo recomendado após o `init`: "1. doctor e audit").
   - Cenário: quem segue o passo 1 do fluxo do HOW_TO_USE ou a tabela de `docs/cli.md` e roda `aifw audit` recebe exit 1, `MANIFEST_INVALID: argument command: invalid choice: 'audit'` (reproduzido). O grep do critério de aceitação procura `aifw audit` literal e não pega essas três menções, mas o Scope pede a remoção das docs.
   - Severidade: baixa (só documentação), porém provada.

### Ressalvas (sem prova de falha)

- Gate antigo com `enforcement: audit`: o `instructions-integrity` vira aviso (`warnings`), não bloqueio. Não é silencioso, mas a nota de migração (`docs/migrations.md`, item 3) e o ADR dizem que "reprova". O exemplo antigo da doc usava `hard`, então o caso documentado bloqueia.
- A mensagem do gate órfão diz "set one for this gate in .aifw/gates.yaml" (configure um comando), enquanto a migração manda remover o gate. Cumpre o critério ("sem resultado"), mas orienta a pessoa para o lado oposto.
- `docs/flutter-mobile.md` agora diz que a detecção de plataformas ocorre "durante o `adopt analyze`", que exige `--existing` (`POLICY_CONFLICT: Brownfield adoption requires --existing`); para projeto Flutter novo não há mais comando que mostre essa descoberta.
- `evals/assessment/traceability-cases.yaml:208` ainda usa `REQ-CONTEXT-INSTRUCTIONS` como caso de avaliação; é dado estático do eval, sem efeito em código.
- `scripts/generate_cli_reference.py --check` não foi executado por mim (o hook barrou o script); a referência gerada não contém `audit` nem `instructions`.

Resultado: reprovado
