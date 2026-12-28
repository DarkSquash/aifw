# Quality gates e auditors

## Três formas de enforcement

| Modo | Uso | Falha |
| --- | --- | --- |
| `hard` | resultado determinístico: schema, teste, build, contrato, map freshness | bloqueia |
| `audit` | julgamento: arquitetura, UX, ameaça, observabilidade | gera warning/finding; política pode exigir revisão |
| `human` | aceitação de risco, L3, produção ou efeito externo | bloqueia sem aprovação |

Auditor não é sinônimo de teste. Ele recebe escopo, policy IDs e evidências, registra findings com severidade e evita afirmar certeza onde há julgamento.

## Configuração

`.aifw/gates.yaml` seleciona gates por L0–L3. Um gate pode usar built-in (`manifest`, `project-map`, `human-approval`) ou comando como array:

```yaml
- id: tests
  enforcement: hard
  levels: [L1, L2, L3]
  command: [npm, test]
```

O comando é executado diretamente, sem shell implícito. `workingDirectory` deve permanecer dentro da raiz do projeto. Saída é limitada e armazenada como evidência; secrets continuam proibidos. Cada comando tem 600 s; no timeout, o executor mata a árvore de processos que o gate iniciou (`taskkill /T /F` no Windows, o grupo de processos no POSIX), inclusive os netos de um shim `.cmd` ou de um `uv run`, e o gate falha.

No Windows, shims batch conhecidos da stack, como `flutter` e `dart`, são resolvidos pelo executor e executados pelo `cmd.exe` de forma explícita. Isso não transforma gates arbitrários em strings de shell. Profiles podem fornecer receitas por ambiente; o projeto copia a receita aplicável para `.aifw/gates.yaml` e mantém evidências de outros executores na CI.

Sem o gate `tests` no `.aifw/gates.yaml`, a suíte inteira é do CI obrigatório do PR: no PC rodam só os testes ligados à mudança, e o `aifw validate` roda os outros gates (ADR-0106). Gate `tests` presente sem comando continua bloqueando. Só o repositório do aifw retirou o gate; scaffold e profiles continuam com ele.

## Política progressiva

- L0: manifesto, descoberta e evidência.
- L1: testes focalizados, mapa e regras básicas da stack.
- L2: integração/contratos, segurança ou acessibilidade conforme os sinais, revisão independente.
- L3: todas as regressões relevantes, threat model, migração/rollback, auditoria e aprovação humana.

Um gate selecionado sem comando ou built-in retorna `not-run`. Hard/human `not-run` bloqueia. Audit `not-run` é warning visível. Com aprovação humana exigida e ainda ausente, o relatório traz um só resultado `human-approval`, que substitui o gate sem comando do `gates.yaml`. Em `validate --change` de nível L2 ou L3, `independent-review.md` ausente vira o resultado `not-run` do gate `independent-review`. Em `validate --change` de nível L2 sem aprovação registrada, o relatório traz um aviso `human-approval` em `audit`, que não bloqueia `spec status --set ready` nem `spec archive` (ADR-0095).

O `init` aplica a receita do profile escolhido (hoje só `profiles/python/gates.yaml`) e a ajusta ao projeto: usa o gerenciador do lockfile (pnpm, yarn ou bun no lugar do npm), prefixa `uv run` quando há `uv.lock` e deixa sem comando o gate cujo script (`package.json`) ou ferramenta (`pyproject.toml`, `requirements*.txt`) o projeto não declara, para a validação pedir a configuração em vez de falhar por programa ausente. Sem esses arquivos ainda (projeto novo), a receita fica como está. Sem profile, o `init` preenche só o gate `tests`, quando a raiz mostra uma única stack: Node com script `test` (menos o de exemplo do npm), `flutter test` ou `dart test` com a pasta `test/`, Python com pytest declarado, `go test ./...` ou `cargo test`, com o mesmo ajuste de gerenciador e `uv run`. Comentário não declara teste; `go.mod` precisa da linha `module` e `Cargo.toml`, de `package` ou `workspace`. Sem teste declarado, com mais de uma stack (Maven, Gradle, PHP e Ruby contam) ou com manifest ilegível, o gate fica sem comando: configure-o, e os demais, em `.aifw/gates.yaml`. Os scaffolds incluem `secret-scan` (hard, L1+), `independent-review` (hard, L2+: `Resultado: reprovado` ou a falta da linha bloqueia o `validate --change` e o `spec archive`; ADR-0076; com docs/project-blueprint.md no projeto, falham também a falta da linha `Mapa:` e `Mapa: desatualizado`, e passam `Mapa: atualizado` e `Mapa: sem efeito`, ADR-0101) e `session-conformance` (L2+, `audit` sem profile e `hard` no profile python, que roda `aifw runs show` sobre a última sessão). Este último reprova falhas repetidas sem caso de impasse e respostas encerradas ignorando o aviso do Stop; código ainda não verificado e edições em arquivos de controle aparecem como notas.

O gate `project-documents` (`audit`, L1+, nos projetos novos e no profile python) confere se cada documento da lista `documents` do Charter existe (arquivo ou pasta). Falta de arquivo ou pergunta não respondida vira warning, que com `enforcement: audit` não bloqueia (com `hard`, bloqueia); lista vazia passa. Projetos criados antes dele só o ganham se ele for acrescentado ao `.aifw/gates.yaml` ([migração](migrations.md)).

## TDD por risco

Feature ou bugfix: teste falha pela razão esperada, implementação mínima, teste passa, refatoração mantendo verde. L2/L3 acrescentam testes de contrato/integridade e revisão independente. “Cobertura alta” não substitui cenários que representam o risco real.

## Evidência de conclusão

O relatório deve registrar comando/fonte, instante do workflow, status, resumo e referências. A conclusão cita evidência fresca; não reutiliza uma execução antiga após novas alterações.
