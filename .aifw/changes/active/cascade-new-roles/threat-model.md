# Threat model — cascade-new-roles

Escopo: erro de agente, não agente malicioso (ADR-0034, ADR-0037).

| Ameaça | Onde | Mitigação |
| --- | --- | --- |
| Diff, spec ou segredos enviados ao Google pelo `agy` | invólucros Neon | só diff, spec e critérios entram no prompt; o hook continua negando leitura de segredos; `agy` em `--mode plan` (sem ferramentas de escrita) |
| Revisor externo editando o projeto | `agy` | hook nega `agy` a revisor sem `--mode plan`, com outro modo (`-m`/`--mode`) ou com flag que concede escrita (`--yolo`, `--dangerously-skip-permissions`, `--approval-mode`); revisores só escrevem `independent-review.md`, e o tester também `evidence/screens/` |
| Brecha de segurança no código do produto (back ou front) passando na revisão | aifw-security | checklist de segurança no prompt; roda em CRITICAL e em todo diff de código sensível (inclui `shell.py`, `hooks.py`, permissões e caminhos `auth*`); achado provado reprova |
| Merger mergeando L3 CRITICAL ou mudança ruim | Multica | Merger lê o nível no `change.yaml` que o PR toca (`active/` ou `archive/`) ou na linha `AIFW:` do corpo, e sem nenhum dos dois não mergeia; recusa L3 CRITICAL e, com `change.yaml`, todo `metadata.level: L3`; exige checks verdes; comenta o porquê; squash é revertível |
| Commit sem assinatura na main | Merger | só `gh pr merge --squash` (commit assinado pelo GitHub); proibido rebase local e push direto |
| Tester subindo app que acessa produção | aifw-tester | só ambiente local; prints sem dados reais |
| Credencial do Antigravity exposta | `agy` | credenciais ficam no cache do `agy`; nenhum token passa pelo AIFW |
