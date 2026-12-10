# ADR-0057: Remover audit e instructions

- Status: accepted
- Date: 2026-12-10
- Impact: L2
- Change: `trim-overlapping-commands`

## Contexto

O card PRA-8 pediu para rever os comandos que se sobrepõem ou não têm uso: `audit`, `doctor`, `validate`, `instructions build/check` e `claude projects`. O uso real foi conferido no código, nas skills, nos templates, nos testes e nos `gates.yaml`.

- `aifw audit` junta o manifesto, a descoberta e o estado do `PROJECT_MAP`. O mesmo resultado sai de `aifw map check` e de `aifw adopt analyze --json`. Nenhum hook, skill, template, teste de fluxo ou CI o chama.
- `aifw instructions build/check` e o gate `instructions-integrity` nunca foram usados: nenhum projeto tem `.aifw/project-instructions.md` e nenhum `gates.yaml` liga o gate, só o exemplo em `docs/context-intelligence.md`. A skill cita o recurso, mas ele nunca entrou no fluxo.
- `aifw validate` é o núcleo do fluxo: a skill manda rodá-lo em toda mudança de spec e o archive exige a validação.
- `aifw doctor` é o único que checa Python, Git, Windows e WSL e mostra o estado do Claude Code (`docs/windows-wsl.md`).
- `aifw claude projects` imprime o texto das instruções do Claude Project, que este projeto usa (ADR-0049).

## Decisão

1. Remover `aifw audit` da CLI e das docs.
2. Remover `aifw instructions build/check`, o gate embutido `instructions-integrity`, o módulo `instructions.py`, o template de instruções do projeto, o requisito `REQ-CONTEXT-INSTRUCTIONS`, a entidade `component:agent-instructions` do catálogo, o parágrafo da skill e os testes.
3. Manter `validate`, porque é o núcleo do fluxo e o archive depende dele.
4. Manter `doctor`, porque checa o ambiente (Python, Git, Windows, WSL, Claude Code) e não se sobrepõe aos gates do `validate`.
5. Manter `claude projects`, porque este projeto usa o texto que ele imprime.
6. Manter `discovery.py`, porque `adopt analyze` o usa.

## Alternativas descartadas

- Juntar `doctor` no `validate`: mistura a checagem do ambiente com os gates do projeto e faria o `validate` falhar por causa da máquina, não da mudança.
- Manter `audit` como alias de `map check` ou `adopt analyze`: reintroduz a superfície removida com outro nome.
- Manter `instructions` sem uso: conserva código, template, requisito e testes que nenhum projeto exercita.

## Consequências

- Um `.aifw/gates.yaml` com `instructions-integrity` deixa de ser reconhecido: com `enforcement: hard` o `aifw validate` o trata como gate sem resultado (`not-run`) e bloqueia; com `enforcement: audit` vira só aviso. Em ambos os casos, remova o gate de `.aifw/gates.yaml`. A nota de migração em `docs/migrations.md` e o CHANGELOG descrevem o passo.
- Os blocos `<!-- aifw:instructions -->` já gerados em `AGENTS.md` e `CLAUDE.md` viram texto do usuário: nada mais os atualiza e podem ser apagados à mão.
- Quem usava `aifw audit` passa a rodar `aifw map check` e `aifw adopt analyze --json`.

## Rollback

Reverter o commit da mudança e rodar `aifw claude enable` para regenerar a skill. Nenhum formato persistido muda; `docs/cli-reference.generated.md` e `PROJECT_MAP.md` voltam com o revert ou são regenerados com `scripts/generate_cli_reference.py` e `aifw map build`.
