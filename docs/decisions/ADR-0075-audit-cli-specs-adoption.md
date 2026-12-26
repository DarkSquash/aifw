# ADR-0075: CLI, specs, adoção e contexto (auditoria geral, etapa 2)

- Status: accepted
- Date: 2026-12-19
- Impact: L2
- Change: `audit-cli-specs-adoption`, PRAC-22
- Emenda: o [ADR-0095](ADR-0095-audit-small-items.md) mudou o `adopt status` da adoção aprovada: ela continua `current` e lista o que mudou.

## Contexto

A etapa 1 da auditoria geral de 2026-12-18 ([ADR-0074](ADR-0074-audit-hook-reliability.md)) corrigiu o hook e a aprovação. Ficaram para esta etapa os bugs que não passam pelo hook: a CLI, a validação de specs, os gates, o impasse, o `secrets scan`, a adoção de projeto existente, o intake, o índice de contexto, a integração com o Claude Code e o avaliador. Todos foram reproduzidos na auditoria e conferidos de novo no código da `main` em 2026-12-19.

Os três problemas de fundo:

- a CLI sai com 1 em qualquer erro, embora a doc prometa 2 para bloqueio, e age na pasta corrente mesmo quando ela é uma subpasta do projeto;
- validação e adoção aceitam estados que não deviam passar (delta sem operação, id já usado, artefato dado como vazio pelo título da mudança) e reescrevem o que a pessoa já revisou;
- descoberta, índice de contexto e `secrets scan` olham arquivos diferentes dos que o git considera parte do projeto.

## Decisão

1. **Um código novo, `BLOCKED`, e saída 2 em bloqueio.** `update_status`, `archive_change` e `assert_current_validation` usam `BLOCKED`. A CLI sai com 2 para `BLOCKED`, `APPROVAL_REQUIRED` e `IMPASSE_OPEN`, e com 1 para os outros erros. "Mudança não encontrada" continua `NOT_READY`. Reaproveitar `NOT_READY` obrigaria a separar por mensagem; um código por tipo de bloqueio seria mais do que a CLI precisa.
2. **A CLI sobe até a raiz.** Todo comando procura o `aifw.yaml` na pasta corrente e nas de cima, como o hook já fazia. Sem projeto, só rodam `init`, `doctor`, `template list`, `claude install`, `claude projects`, `secrets scan` e `change classify` sem `--diff`; os outros falham com `NOT_READY` e "rode `aifw init`". `init` dentro de um projeto é recusado com `POLICY_CONFLICT`, sem flag para forçar: ninguém pediu projeto aninhado.
3. **`adopt apply` só acrescenta.** Uma entidade que já está no catálogo nunca é reescrita; um candidato com id de entidade `manual` é pulado e listado. A aprovação da adoção só é derrubada quando entra algo novo. Quem quer redescobrir uma entidade apaga a entrada do catálogo, e o apply a recria. `adopt status` compara a descoberta salva com uma nova e mostra `stale` com o que entrou e saiu.
4. **Descoberta e índice de contexto seguem o git.** Os dois usam `git ls-files -co --exclude-standard`; sem git, continua o inventário com a lista fixa de pastas. Um Component por pasta, e ids repetidos param a análise com os caminhos. Manifest ilegível vira item de revisão em `unknowns`.
5. **`secrets scan --history` sem git é erro** (`NOT_READY`), não um estado novo `skipped`, que exigiria mudar o gate e quem lê o resultado. O `scan` lê os arquivos por linha, sem limite de tamanho, e inclui `.aifw/changes/`.
6. **Link de documento só precisa existir dentro da raiz.** O link nunca é lido, só testado; a regra mais estrita (`safe_path`) continua valendo para dependências e fontes, que são lidas e entram no hash. O hash normaliza o fim de linha, e o gate `context-integrity` diz os códigos e os primeiros caminhos que falharam.
7. **`claude check` compara por conteúdo e `enable` filtra por hook.** O check compara o sha256 do rodapé da skill e de cada subagente com o template atual, não só a versão. O `enable` tira só os comandos do AIFW de cada entrada de `.claude/settings.json` e mantém a entrada quando sobra um hook da pessoa; os dois recusam com `POLICY_CONFLICT` um `hooks` com forma inesperada.
8. **Documentação não levanta sinal de auth nem de deploy.** Um arquivo `.md`, `.txt`, `.rst` ou sob `docs/` não marca `touchesAuth` nem `production`; `constitution` e `frameworkCore` continuam.
9. **A lista de revisores sai da cascata.** O contexto do avaliador monta "Revisores desta mudança" a partir da regra de revisão da classe (complexidade e nível) mais os gatilhos; o `aifw-adversary` só aparece onde a cascata o pede. `author`, `authors` e `authoring` deixam de contar como auth.

## Fora desta etapa

Ficam para a pessoa decidir na etapa 3, sem mudança aqui:

- revisão `reprovado` em projeto novo;
- a base do piso do diff, que continua comparando com `HEAD` (o merge-base deixaria CRITICAL toda mensagem de uma branch que já tocou código sensível);
- drift de documento derrubando o gate `context-integrity`, como pede REQ-CONTEXT-GATES (aqui o gate só passa a dizer o motivo);
- tentativa inconclusiva no limite do impasse, que continua contando só `failure`;
- a adoção deste repositório.

## Consequências

- Scripts que esperavam saída 1 em bloqueio passam a receber 2.
- Comando rodado numa subpasta passa a agir na raiz. Arquivos gravados antes em `subpasta/.aifw/` ficam órfãos e podem ser apagados.
- Ids repetidos nas specs aceitas de projetos existentes só bloqueiam quando um delta novo os usa; as specs atuais não são revalidadas entre si.
- O hash de contexto muda uma vez para documento gravado em CRLF: `context check` mostra `DOCUMENT_CHANGED` até o próximo `context index --write`.
- O `secrets scan` lendo `.aifw/changes/` pode achar chave de exemplo em evidência antiga; a linha aceita o marcador `aifw:allow-secret`.
- O timeout do gate mata a árvore de processos que o gate iniciou, e só ela.
- Projetos com skill ou subagente instalado de um template antigo da mesma versão passam a ver o aviso do `claude check` até rodar `aifw claude enable`.

## Reversão

Reverter o commit do squash. Nenhum formato de arquivo muda: a escrita de YAML só acrescenta aspas, e o leitor antigo lê o resultado; o relatório de adoção antigo continua com o digest aceito.
