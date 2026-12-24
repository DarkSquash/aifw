# Revisão independente — intake-documents

## Security

Modelo: gemini-4-neon-high; conversation_id: 6ecd51da-6824-466e-b3e8-73fa80b1e24e

**Escopo:** diff de `intake-documents` (commit bc5cbd7), proposta e os dois deltas. Nenhum achado provado. O diff não toca os arquivos do hook nem `.aifw/permissions.yaml`, e não traz dependência nova nem segredo. A suíte não foi executada. Conferência por leitura de código, sem reprodução.

O revisor externo apontou três achados (dois "Alta", um "Média"). Nenhum se confirmou como brecha introduzida pelo diff, então viraram as ressalvas 1 a 3.

**Ressalvas**

1. **`template copy --output` grava em pasta de controle (baixa, já existia).** `aifw` está em `READ_ONLY` (`python/aifw/shell.py:142`) e `copy_template` só exige caminho dentro do projeto (`python/aifw/specs.py:761-771`), então o comando pode criar arquivo em `.aifw/impasses/` ou `.claude/` sem `deny` nem `ask`. Um YAML inválido em `.aifw/impasses/` faz `load_cases` lançar erro, e o hook responde `ask` no lugar de todo `deny`. O comando é de 0.4.0; o diff só acrescenta a instrução de usar o `path` do Charter como `--output`. Exige um `path` apontando de propósito para pasta de controle; o comando não sobrescreve e o conteúdo é um template fixo. Vale uma mudança própria.
2. **`documents[].path` só é conferido na escrita.** Um Charter editado à mão com caminho fora do projeto pode ser aprovado. O gate trata esse caminho como documento ausente e não lê nada fora do projeto.
3. **`path` aceita metacaracteres de shell.** O hook analisa a linha inteira como qualquer outro comando, e quem controla o Charter também controla `.aifw/gates.yaml`, cujos comandos o `validate` já executa.
4. **Caminho UNC no Windows.** `project_path` chama `resolve()` antes de recusar (`python/aifw/common.py:346-353`), o que pode disparar acesso SMB. A função já existia; não testado.
5. **Remoção de `assess verdict`.** A entrada segue em `APPROVALS` e `record_verdicts` em `APPROVAL_CODE`. Isso só nega a mais, e o ADR-0087 já registra o ajuste.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 02ad98ea-618d-4f49-9690-fe545409fc48

**Achados provados**

1. **A documentação e a skill afirmam que `spec archive` cita cada bloqueio, e ele não cita (média).** `docs/spec-lifecycle.md:44`, `mudancas.md:39`, `python/aifw/specs.py:590-594`. Com uma mudança `ready` e um cenário sem verificação, `spec archive` saiu com 2 e imprimiu só `BLOCKED: Archive has validation or traceability blockers.`
2. **O CHANGELOG e a migração omitem `aifw claude install`, embora o `/aifw` global tenha mudado (baixa).** Quem segue a migração roda só `aifw claude enable`, e `/aifw new` e `/aifw adopt` ficam sem a instrução de `documents`. O `claude check` do worktree devolveu `global /aifw command is outdated`.

**Ressalvas**

- `intake set` aceita caminho absoluto dentro do projeto; em outra máquina o gate avisaria falta com o arquivo presente (reproduzido).
- O Neon afirma que `path: '   '` e `..\outside.yaml` passam em Linux; no Windows são recusados. Não verificado em POSIX.
- Charter editado à mão com id repetido ou caminho fora do projeto passa em `load_charter` e `approve`; a spec só cobre `intake set`.
- Com `enforcement: hard` no `gates.yaml` o warning vira blocker, e `docs/quality-gates.md` diz "nunca bloqueio".
- `runbook` em `docs/runbooks` passa num projeto recém-criado, só com o README (comportamento documentado: arquivo ou pasta).
- `found` de c4 casa `docs/architecture/c4/README.md`.
- `scripts/update-local.ps1:77` roda só `claude enable`, então o `/aifw` global fica velho por ali (anterior a esta mudança).

Resultado: reprovado
