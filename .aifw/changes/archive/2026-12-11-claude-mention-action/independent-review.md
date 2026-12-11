# Revisão independente — claude-mention-action

## Adversário

### Escopo revisado

Esta é a rodada de correção 2. Conferi os achados e as ressalvas de `evidence/independent-review-2.md` contra o diff desde a revisão anterior (`rc-round2.diff`, só em `.github/workflows/resolve-conflicts.yml`), o `design.md` atual, o `proposal.md` (Acceptance 1–7), `specs/github-claude-action.delta.yaml` e a seção "Rodada 2" de `evidence/checks.txt` (script `scratchpad/adv/r2.sh`). Não refiz a caça no código já revisado.

O hook nega a este revisor rodar scripts e `git init` mesmo no scratchpad. Por isso não executei experimentos novos. Uso a saída de `r2.sh` registrada em `checks.txt` e leio o código. Confirmei com `gh repo view` que o repositório é `PUBLIC`.

### Conferência dos achados anteriores

1. Marcadores enviados quando o grep sai com 2 (alta): **corrigido**. Nas linhas 114–121, `set +e`, `rc=$?`, `set -e` e `[ "$rc" -ne 1 ] && exit 1` fazem o job falhar com 0 (marcador) e com 2 (erro). O cenário do rename/rename com marcadores em `c.txt` (caso E de `r2.sh`) agora termina em `grep rc=2 ... final exit=1` e não gera commit novo. O caso D (marcadores sem erro) termina em `rc=0` e também falha. O `set -e` volta antes do `git add`, do `commit` e do `push`, então uma falha neles continua derrubando o job.
2. O extraheader do checkout vencia o token do app (ressalva 1): **corrigido**. Com `persist-credentials: false` na linha 67, o checkout não deixa nenhuma credencial do `GITHUB_TOKEN`, e o push leva só a credencial da URL. Não há regressão no `git fetch origin` da linha 72, porque o repositório é público.
3. Conflito em binário ou em rename commitado sem aviso (ressalva 5): **corrigido nos casos citados**. O laço das linhas 84–89 falha antes de chamar a API quando o arquivo não existe (`[ ! -f ]`) ou é binário (`grep -Iq .`). Os casos A (binário) e B (rename/rename) de `r2.sh` terminam em `merge exit=1` sem `conflict=true`, e o caso C (texto) segue normalmente. Falta um caso, descrito na ressalva 1 abaixo.
4. Bash não bloqueado (ressalva 2): **corrigido na configuração**. A linha 105 passa `--disallowedTools "Bash"`, e a regra de negar prevalece sobre a de permitir na CLI.
5. Design divergente (ressalva 3): **corrigido nos pontos apontados**. O `design.md` agora descreve `persist-credentials: false`, o laço de binário e de arquivo ausente, o grep com checagem explícita do código de saída e o `git add` só dos arquivos em conflito, o que bate com o workflow. A linha que sobrou está na ressalva 2 abaixo.
6. `change.yaml` com o escopo antigo (baixa): **continua igual**. É núcleo fixo e só muda por comando do aifw, como o agente principal avisou. Fica registrado e não reprova nesta rodada.

### Achados novos

Nenhum achado provado.

### Ressalvas (sem prova executada, não reprovam)

1. **Conflito modify/delete (e rename/delete) passa pelo laço novo e é commitado sem aviso.** Num conflito modify/delete, o git deixa no disco a versão modificada ("Version HEAD of m.txt left in tree"), e o caminho aparece em `--diff-filter=U`. O arquivo existe e é texto, então passa pelas linhas 84–89. A action é chamada (custo de API), mas não há marcador para resolver e ela não consegue apagar o arquivo: sem Bash, o Edit não remove arquivos. O grep final sai com 1, o `git add` mantém o arquivo e o push envia um merge que desfaz a remoção feita de um dos lados. A mensagem do laço ("arquivo removido ... resolva à mão") e o `design.md` ("falha ... se algum desses arquivos não existir no disco (removido/renomeado)") mostram que a intenção era mandar esse caso para resolução à mão, mas o critério implementado (o arquivo existe no disco) não cobre o modify/delete. Não é violação literal da spec, porque não vai marcador para o push. O hook me impediu de executar o cenário: a conclusão vem do comportamento documentado do git. Correção barata: incluir no laço um teste de que o caminho existe nos dois lados, por exemplo `git ls-files -u -- "$f"` com os estágios 2 e 3 presentes, ou `git cat-file -e :2:"$f" && git cat-file -e :3:"$f"`.
2. **O `design.md` (Risks) ainda diz "Sem o app do Claude instalado o push sai com `GITHUB_TOKEN`".** Com `persist-credentials: false`, a única credencial do push é `steps.claude.outputs.github_token`. A frase só seria verdadeira se a action devolvesse o `GITHUB_TOKEN` quando falha a troca OIDC, e isso não foi verificado. O mais provável é a action falhar e o push nem rodar. O efeito é só na documentação.
3. A Acceptance 3 ("só ferramentas de leitura e edição") depende de a CLI, em modo não interativo, negar as ferramentas que não estão em `--allowedTools` e que pedem permissão (Write, WebFetch, NotebookEdit, MCP que a própria action injeta). Sem rede, não verifiquei a lista final de ferramentas que a action monta no modo automação. O Bash está negado explicitamente.
4. Continua valendo o que a rodada anterior registrou: o `actionlint` não foi rodado, o caminho feliz completo (merge resolvido, commit e push) não aparece em `r2.sh`, e há falso positivo com `=======` de setext em Markdown (o job falha com segurança).

## QA

Revisor único da segunda etapa (o adversário já rodou). Revisei o workflow final, incluindo o ajuste pós-adversário (modify/delete passa a exigir os estágios 2 e 3 do índice, linha 85 do workflow) e a frase corrigida do `design.md`.

### Critérios de aceitação

1. Gatilhos e cobertura do push: **coberto**. `.github/workflows/resolve-conflicts.yml` linhas 3–7 (`pull_request` opened/synchronize/reopened; `push` em `main`); o parse YAML confere `on` e os jobs `find`/`resolve`. No push, `gh pr list --base main --state open` com filtro `isCrossRepository | not` (linhas 38–40).
2. Sem conflito, sem chamar a action: **coberto**. Linhas 73–77 abortam o merge e gravam `conflict=false`; o passo da action tem `if: steps.merge.outputs.conflict == 'true'` (linha 93). Evidência: `evidence/checks.txt`, caso sem conflito (`conflict=false`, sem MERGE_HEAD).
3. Só leitura e edição, sem Bash/git: **coberto na configuração**. Linhas 103–105 (`--allowedTools "Read,Edit,Grep,Glob"`, `--disallowedTools "Bash"`) e prompt que proíbe git. Não verificado em execução real (ver ressalva 1).
4. Marcador restante falha sem push; senão commit e push: **coberto**. Linhas 113–128, com `rc` explícito (só `rc==1` segue). Evidência: `checks.txt`, rodada 1 (marcador restante: exit 1, sem commit; resolvido: commit criado, push falhando só na autenticação) e rodada 2, casos D (rc=0) e E (rc=2), ambos exit 1 sem commit.
5. Push com `steps.claude.outputs.github_token`; chave só por secret: **coberto**. Linhas 96, 110 e 128. `persist-credentials: false` (linha 67) impede o extraheader do `GITHUB_TOKEN` de vencer o token do app. Nenhuma chave literal no arquivo.
6. Fork ignorado e concorrência por PR: **coberto**. Fork: linhas 32–36 (evento de PR) e filtro do `gh pr list`. Concorrência: linhas 52–54 (`group` por número do PR, `cancel-in-progress: false`), com `fail-fast: false`.
7. YAML válido e suíte passando: **coberto**. Reexecutei: parse YAML ok; `python -m pytest -q` deu `3015 passed in 115.26s`; `aifw spec validate claude-mention-action --json` deu `pass: true, findings: []`.

### Ajuste pós-adversário (modify/delete)

- A linha 85 do workflow agora exige `git cat-file -e ":2:$f"` e `":3:$f"`, além de arquivo existente e de texto. Evidência: `checks.txt`, rodada 3, caso F (modify/delete: exit 1 com a mensagem "resolva à mão") e caso G (conflito de texto normal: exit 0, `conflict=true`, `files=f.txt`). Resolve a ressalva 1 do adversário. A mensagem de erro do workflow e o `design.md` (Risks, linha 26) agora coincidem com o comportamento.
- `design.md`, "Risks", linha 25: a frase sobre o push com `GITHUB_TOKEN` foi trocada por "o push usa só o token de saída da action; sem o app do Claude instalado ele pode falhar e nada é enviado". Coerente com `persist-credentials: false` e com o ADR-0059 ("Sem o app do Claude instalado, o token não serve para redisparar o CI"). Resolve a ressalva 2 do adversário.

### Spec e requisitos

- `REQ-GHCLAUDE-CONFLICT` e `SCN-GHCLAUDE-CONFLICT`: cobertos pelos passos `merge`, `claude` e final; o caminho completo com a action real não foi executado (ressalva 1).
- `REQ-GHCLAUDE-SAFE` e `SCN-GHCLAUDE-SAFE`: sem chamada sem conflito (critério 2), fork ignorado (critério 6), sem push com marcadores (critério 4). Cobertos.
- Nada além do pedido: o workflow só resolve conflitos; o `@claude` genérico ficou fora, como o non-goal diz.
- `tasks.yaml`: as duas tarefas estão `done`. `.github/workflows/claude.yml`, listado em `paths`, nunca foi rastreado e não existe no disco (`.github/workflows` tem só `ci.yml` e `resolve-conflicts.yml`), então a remoção é vazia e correta.

### Documentação

- `docs/decisions/ADR-0059-claude-mention-action.md`: reescrito para o escopo final (resolver conflitos; shell faz merge/commit/push; ferramentas `Read,Edit,Grep,Glob`; token do app; alternativas e consequências). Coerente com o workflow. O ADR não cita a falha em conflito modify/delete, rename ou binário; isso está no `design.md`. Não bloqueia.
- `CHANGELOG.md`: a entrada "Adicionado" descreve o workflow final (PR e push na `main`, só com conflito, fora de forks, ADR-0059). Coerente.
- ADR numerado em sequência (0058 para 0059).

### Standards

Padrões documentados do repositório (AGENTS.md, ADR e CHANGELOG em português) seguidos. A mudança é só YAML de workflow e docs. Permissões mínimas por job (`contents: read` no topo; `write` só no job que faz push; `id-token: write` para a troca OIDC da action). Nenhuma entrada não confiável interpolada direto em `run:` (os valores passam por `env:`); o prompt interpola só `matrix.pr.base`, `matrix.pr.number` e a lista de arquivos, que vêm de PR do próprio repositório (fork excluído). Smell leve, questão de juízo: a linha 85 junta quatro testes numa só condição.

### Ressalvas (não reprovam)

1. Limite conhecido: o workflow não rodou no GitHub (sem `actionlint`, sem execução real da action). A evidência vem dos passos de shell extraídos e rodados em repositórios temporários. O caminho feliz completo (action edita, commit, push com o token do app) e a negação real de ferramentas fora de `--allowedTools` ficam sem prova. O primeiro PR com conflito será o teste real.
2. `change.yaml` mantém título e `summary` do escopo antigo ("Responder a @claude ..."); só muda por comando do aifw. O `approval.md` registra um "sim" às 04:51Z, e não verifiquei que ele cobre o escopo final de resolução de conflitos. O agente principal deve confirmar que isso é aceito, ou pedir nova aprovação.
3. `design.md`, "Approach", descreve a falha como "arquivo não existir no disco (removido/renomeado) ou for binário" sem citar os estágios 2 e 3; o item de "Risks" (linha 26) cobre. Inconsistência menor de texto.
4. Falso positivo conhecido: `=======` legítimo em Markdown faz o job falhar com segurança (já em "Risks").

Resultado: aprovado com ressalvas
