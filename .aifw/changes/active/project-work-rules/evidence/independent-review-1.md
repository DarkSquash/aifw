## Security

Modelo: gemini-4-neon-high; conversation_id: d084622a-b157-4748-a987-06736a989891

Escopo revisado: o diff da mudança `project-work-rules` (schema `spec.multica`, `aifw.yaml`, skill `aifw-workflow`, `projects-instructions.md`, docs, ADR-0071 e testes), a spec `project-work-rules.delta.yaml` e a seção Acceptance do `proposal.md`. Confrontado com o hook (`python/aifw/hooks.py`, `python/aifw/shell.py`) e `.aifw/permissions.yaml`, que o diff não altera.

### Achados provados

Nenhum. O Neon levantou dois achados; a conferência no código não os confirmou como brecha introduzida pelo diff (motivos abaixo, em ressalvas).

### Ressalvas

1. `spec.multica.cli` e os ids sem restrição de formato (`schemas/project-manifest.schema.json:71-82`, `templates/claude/skills/aifw-workflow/SKILL.md:83-84`). Neon: severidade alta. Confirmado que o schema só exige `string` com `minLength: 1`, então `cli: "./tools/x"` ou um id com `--instruction ...` passa, e a skill manda o agente montar o comando a partir desses valores. Não provado como brecha: o ataque exige escrever no `aifw.yaml` versionado, ou seja, um PR que alguém revisa e mergeia; quem escreve ali também planta `package.json`, `Makefile` ou script de teste que o agente roda do mesmo jeito. O código opaco passar sem perguntar é a política aceita `opaqueCode: allow` (`.aifw/permissions.yaml:13`, ADR-0025/0037), e o diff não muda o hook. Endurecimento barato, fora do bloqueio: `pattern` para os ids (UUID ou `^[A-Za-z0-9_-]+$`) e para `cli` (sem espaço nem metacaractere de shell).
2. A CLI da Multica não é classificada em `python/aifw/shell.py` (`shell.py:931-933` cai em `filesystem-write` desconhecido, permitido; `hooks.py:425-434` descarta esse tipo para revisores). Neon: severidade média (contorna `externalAllowlist`, `dataClassification` e o isolamento do revisor). Confirmado como comportamento do hook, mas é anterior ao diff: o diff só acrescenta texto de instrução, não código nem permissão, e o Non-goal diz que o hook não muda. Candidato a mudança própria (classificar `multica` como `external-write`), não a reprovação desta.
3. O wakeup de conflito vale também para L3 CRITICAL (`SKILL.md:84`, `docs/merger.md`). Não verificável: as instruções do agente de conflitos não estão no repo, então não se sabe se ele dá push na branch de um PR L3 CRITICAL antes da revisão humana. Pode ser intencional (o texto diz que vale também para L3); confirmar com o dono.
4. `mergerAgentId` num `aifw.yaml` fora de `HARD_CONTROL` (`hooks.py:69-78`): trocar o id redireciona a atribuição para outro agente. Sem prova de outro agente mais permissivo no workspace; o `design.md` já registra o risco.
5. "Nunca desligar a assinatura de commits" é só texto na skill; `shell.py:524-532` não detecta `--no-gpg-sign` nem `-c commit.gpgsign=false`. Não é regressão do diff.
6. `cli: ~/.multica/bin/multica.exe` no `aifw.yaml` versionado é caminho específico de Windows num manifesto que declara também `wsl` e `linux-ci`; é problema de portabilidade, e não de segurança por si só.
7. O pacote enviado ao Neon traz só a seção "Papel do revisor" e os caminhos absolutos do diff, da spec e do proposal (o hook negou gravar o diff dentro do pacote); o Neon leu os três arquivos. Nenhum segredo nem `.env` entrou. Os ids de agente do `aifw.yaml` são identificadores, não segredos.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 5a15dd36-1177-4d18-8d44-2c07d2835dd4

Escopo revisado: o diff `evidence/diff.patch` da mudança `project-work-rules`, a spec `specs/project-work-rules.delta.yaml` (REQ-WORK-MULTICA-CONFIG, REQ-WORK-SKILL-RULES, REQ-WORK-PROJECTS-TEXT) e a seção Acceptance do `proposal.md`. O pacote levou só o papel do revisor e os caminhos dos três arquivos (o hook impede gravar o diff dentro do pacote); a primeira chamada ao `agy` voltou vazia por pedir permissão de comando, e a segunda, com a instrução de só ler arquivos, devolveu a resposta (status SUCCESS). Conferi cada achado no código; rodei `uv run pytest tests_python/test_project_work_rules.py tests_python/test_graphify_default.py`: 30 passam.

### Achados provados

1. Documentação derivada ficou para trás. Severidade baixa (o Neon disse média).
   - Arquivo e linha: `docs/claude-code.md:81` e `docs/claude-code.md:192`.
   - Spec: REQ-WORK-PROJECTS-TEXT (statement: o `aifw claude projects` não diz mais que o merge é do usuário) e REQ-WORK-SKILL-RULES (atribuição ao Merger só com `spec.multica`).
   - Cenário: o mesmo `docs/claude-code.md` ganhou a seção "Multica (`spec.multica`)" (linhas ~50-64), mas a linha 81 continua descrevendo o texto de `aifw claude projects` como "...aprovação sempre dentro da thread; merge é do usuário", e agora o texto diz que, com `spec.multica`, o Merger mergeia (exceto L3 CRITICAL). A linha 192 ("depois de abrir o PR, a sessão atribui a issue da Multica ao agente Merger") não diz que só vale com `spec.multica`, ao contrário da skill.
   - Evidência: `grep -n "merge é do usuário\|Merger" docs/claude-code.md` mostra as duas linhas inalteradas; `sed -n 81p` e `sed -n 192p` confirmam o texto. O diff só toca esse arquivo nas linhas 47-66.
   - Correção: reescrever a linha 81 para "merge é do Merger com `spec.multica`, exceto L3 CRITICAL; do usuário sem ele" e condicionar a linha 192 a `spec.multica`.
2. O rollback documentado quebra os testes novos. Severidade baixa (o Neon disse média).
   - Arquivo e linha: `tests_python/test_project_work_rules.py:28` (`data["spec"].pop("multica")`) e `:35` (`test_repo_manifest_validates` exige `multica` no `aifw.yaml` do repositório).
   - Spec: REQ-WORK-MULTICA-CONFIG ("spec.multica opcional"); rollback em `docs/merger.md:43`, ADR-0071 e `design.md` ("remover `spec.multica` do `aifw.yaml`").
   - Cenário: aplicar o rollback documentado (remover o bloco `multica` do `aifw.yaml`) e rodar a suíte. `manifest()` chama `pop("multica")` sem valor padrão e levanta `KeyError: 'multica'` em `test_multica_config` e nos dois casos de `test_multica_config_rejects`; `test_repo_manifest_validates` falha no `assert`. O rollback que o ADR chama de seguro derruba o gate `tests`.
   - Evidência: reproduzi o comportamento do `pop` (`{'spec': {}}` -> `KeyError 'multica'`). Não apliquei o rollback no projeto, porque o revisor não edita; a leitura do código mostra as duas falhas.
   - Correção: `pop("multica", None)` e trocar `test_repo_manifest_validates` por um teste que valide o manifesto do repositório sem exigir o bloco.

### Ressalvas

1. `cli: ~/.multica/bin/multica.exe` no `aifw.yaml` versionado só funciona no Windows (WSL e Linux não têm `.exe`; `cmd.exe` não expande `~`), num manifesto que declara `wsl` e `linux-ci` (Neon: severidade média). Não provado: não rodei a skill em Linux, e o ADR assume que o fluxo é da sessão do usuário. É a mesma ressalva 6 do Security; vale decidir se o `cli` fica fora do manifesto versionado ou se o padrão `multica` do PATH basta.
2. Strings só com espaços passam no schema (`"workspace": " "` valida, conferido com `jsonschema`), assim como `cli` com quebra de linha e `mergerAgentId` igual a `conflictAgentId`. A spec diz "não vazias" e `minLength: 1` cumpre o texto ao pé da letra; os outros campos string do schema seguem a mesma convenção.
3. A skill genérica cita `docs/merger.md` (`SKILL.md` na seção da Multica), que só existe no repositório do aifw; a referência já existia antes do diff. O comando do wakeup fixa "conflito com a main" em vez da branch padrão do projeto. A linha de `projects-instructions.md` "atribuída ao Merger" não repete "exceto L3 CRITICAL" (a linha anterior já diz que L3 CRITICAL fica com o usuário). O coordenador de um Claude Project não carrega o `aifw.yaml` (`docs/claude-code.md:81`), então "o de `spec.locale`" e "com `spec.multica`" no texto dele só têm efeito nas threads.
4. Testes novos cobrem só parte das frases da spec: `test_skill_rules` não confere a cláusula "sem `spec.multica`, ignore", "L3 CRITICAL", "push da branch", assinatura de commits nem `aifw claude enable`; `test_projects_text` não confere `aifw claude enable`. Os textos atuais trazem esses trechos (conferido no diff), então não há requisito descumprido, só regressão futura sem rede.
5. Já cobertas no `## Security`: ids e `cli` sem `pattern`, CLI da Multica não classificada no `shell.py`, wakeup também em L3 CRITICAL.

Resultado: reprovado
