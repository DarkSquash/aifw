## Security

Modelo: gemini-4-neon-high; conversation_id: 91f649bc-d7ee-4652-a84c-e6eeaaf25e98

### Escopo

- Rodada 1 (Gemini, modo plano): instruções do Merger, da skill e do `aifw claude projects`, schema do manifesto, `aifw.yaml`, `docs/`, ADR-0098, CHANGELOG, testes, o delta da spec e a proposta.
- Edições feitas depois da rodada, conferidas só pelo invólucro (Claude), sem nova chamada ao Gemini: a frase em `templates/claude/skills/aifw-workflow/references/multica.md` (a espera é religada também depois do push que resolve conflito) e quatro linhas em `tests_python/test_project_work_rules.py`.

### Achados

Nenhum.

### Evidência

- `schemas/project-manifest.schema.json`: `additionalProperties: false` continua; `conflictAgentId` mantém o padrão de UUID e só deixou de ser obrigatório.
- Busca no repositório (fora de `.aifw/changes`, `docs/decisions` e CHANGELOG): nenhum código Python lê `conflictAgentId`.
- O diff não toca o hook nem `.aifw/permissions.yaml`.
- `docs/merger.md`: PR `CONFLICTING` continua sem merge, e a resolução de conflito feita pela sessão continua sendo revisada arquivo por arquivo. Nenhuma trava afrouxada.
- Frase nova da skill: religa uma espera que só lê o GitHub (`gh pr view`). Não dá permissão nova. A base da espera fixa `CONFLICTING` como falso, então um conflito novo depois do push volta a acordar a sessão.
- Testes novos: `conflictAgentId` vazio ou fora do formato é recusado; a skill instalada traz a religação da espera; `docs/merger.md` manda reabrir a conversa encerrada. Isso fecha a falta de caso negativo apontada na rodada 1.
- `python -m pytest tests_python/test_project_work_rules.py tests_python/test_cascade_new_roles.py`: 91 passaram. Os demais testes não foram rodados aqui.

### Ressalvas (não reprovam)

- `.aifw/specs/current/project-work-rules.yaml` ainda cita o agente de conflitos nos requisitos. É esperado: o `archive_change` (`python/aifw/specs.py`, linhas 627 a 632) aplica o delta à spec vigente no arquivamento, e o delta altera os três requisitos.
- Até a sincronização pós-merge (arquivar o Craude, regravar as instruções vivas do Merger, tirar o wakeup do `~/.claude/CLAUDE.md`), as instruções antigas seguem valendo fora do repositório. Está previsto na proposta.
- Fora do escopo de segurança: em `templates/claude/projects-instructions.md`, o item de abertura de PR descreve a espera sem citar conflito. Em projeto com `spec.multica` a skill cobre o caso (`references/multica.md`); sem a reserva, vale manter os dois textos alinhados.
- Anterior a esta mudança: o passo 6 do Merger só trata da resolução feita pela sessão (antes, pela sessão ou pelo Craude). Um merge de conflito feito à mão pela pessoa não é citado; o passo 5 continua julgando o PR.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 65dbab38-f0c2-4d96-bae7-0c9f2c944bed

### Escopo

- Rodada 1 (Gemini, modo plano), no eixo Spec e na tentativa de quebrar: o diff, o delta da spec, `proposal.md`, `design.md`, `traceability.yaml` e a spec vigente. O Gemini não achou defeito.
- Conferência posterior, só pelo invólucro (Claude), sem nova chamada ao Gemini: as edições em `references/multica.md` e em `tests_python/test_project_work_rules.py`, e o formato dos dois arquivos de teste alterados.

### Achados

1. `tests_python/test_project_work_rules.py`, linha 99: a verificação de formato do CI falha. Severidade: baixa no efeito, mas impede o merge.
   - Linha da proposta: nenhuma; é regressão no gate `ruff format --check` de `.github/workflows/ci.yml` (linha 29), que faz parte dos jobs `verify`.
   - Cenário: abrir o PR com este diff. O passo `ruff format --check python tests_python scripts setup.py` sai com código 1, e o job fica vermelho.
   - Evidência: rodei o mesmo comando com `python -m ruff` (0.17.1): `1 file would be reformatted, 97 files already formatted`, saída 1. A linha 99 tem 111 caracteres e o limite do `pyproject.toml` é 110. A versão do `HEAD` do mesmo arquivo passa. O CI trava o ruff em 0.16.6, que não rodei.
   - Origem: a linha já estava no diff da rodada 1, e nem o Gemini nem eu a vimos naquela rodada. Não vem das edições posteriores. O gate `lint` do `.aifw/gates.yaml` roda só `ruff check`, que passa, então o `aifw validate` não a pega.
   - Correção: quebrar a chamada `read_text` como o `ruff format` propõe.

### Edições posteriores

- Ressalvas 1, 2 e 4 da rodada 1: fechadas. A frase "ou que resolve conflito" religa a espera depois do push de resolução; os testes novos recusam `conflictAgentId` vazio ou fora do formato e conferem a religação da espera e o texto de reabrir a conversa em `docs/merger.md`. Não achei defeito de conteúdo nessas edições.
- `python -m pytest tests_python/test_project_work_rules.py tests_python/test_cascade_new_roles.py`: 91 passaram. A suíte completa não foi rodada aqui.

### Ressalvas (não reprovam)

- `docs/merger.md`, passo 6: um PR em andamento com merge de conflito já feito pelo Craude fica fora dessa revisão depois que as instruções vivas forem regravadas. Não reproduzido, porque depende de um PR e das instruções na Multica.
- `templates/claude/projects-instructions.md` não cita a religação da espera depois do push que resolve conflito. Concordo com a seção Security que não é defeito: o texto manda esperar até o PR fechar, ser recusado ou ficar com o usuário, o que não se encerra com a resolução do conflito, e a skill traz a regra completa.
- O `purpose` da spec ainda diz "os ids da Multica", no plural. Cosmético.

Resultado: reprovado
