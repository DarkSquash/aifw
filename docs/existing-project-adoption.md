# Adoção de um projeto existente

AIFW v0.2 possui um fluxo brownfield nativo. Ele analisa a base existente, persiste uma proposta factual revisável e atualiza as fontes correspondentes sem alterar código da aplicação.

## 1. Inicializar o control plane

Na raiz real do projeto:

```powershell
aifw init --id app --name "Projeto" --existing
```

Acrescente `--python` num projeto Python; para qualquer outra stack, ou quando o agente ainda precisar recomendá-la, omita a flag (o `init` configura o gate `tests` pela stack da raiz, veja [Quality gates](quality-gates.md)). `init --existing` cria apenas o control plane, os diretórios de specs/changes/adoption e o primeiro `PROJECT_MAP.md`.

## 2. Descobrir sem escrever

```powershell
aifw adopt analyze --json
```

`adopt analyze` detecta fatos verificáveis: manifests, package managers, scripts, dependências, entrypoints, source roots, contratos, CI, ADRs, configurações, documentação e targets conhecidos. Sem `--write`, a operação é somente leitura.

A descoberta olha os arquivos que o git considera parte do projeto (`git ls-files -co --exclude-standard`, sem `.aifw/`): o que está no `.gitignore` fica de fora. Sem git, usa o inventário com a lista fixa de pastas ignoradas. Cada pasta com manifest vira um Component; dois candidatos com o mesmo id param a análise com `POLICY_CONFLICT` e os caminhos, para renomear um deles. Um manifest que não se lê como objeto vira item em `unknowns`, sem interromper a análise.

## 3. Persistir a proposta

```powershell
aifw adopt analyze --write
```

Isso cria:

- `.aifw/adoption/discovery.json`: relatório factual com digest;
- `.aifw/adoption/status.yaml`: estado do processo.

O catálogo e o mapa ainda não mudam nesta etapa.

## 4. Aplicar candidatos factuais

```powershell
aifw adopt apply
```

O comando só acrescenta ao catálogo e atualiza:

- `.aifw/catalog.yaml`;
- `docs/architecture/discovered.md`;
- `PROJECT_MAP.md`.

As entidades novas entram como `origin: discovered`, `confidence: candidate` e owner ainda não confirmado. Uma entidade que já está no catálogo nunca é reescrita, nem a descoberta nem a manual: o candidato com id de entidade manual sai em `skipped`. Para redescobrir uma entidade, apague a entrada do catálogo e rode o `apply` de novo (ADR-0075). A saída lista em `entities` só o que entrou e em `missingSources` as entidades descobertas cuja fonte não existe mais. A aprovação anterior só cai quando entra algo novo.

## 5. Revisar e aprovar

Revise responsabilidades, boundaries, owners, relações e unknowns. Corrija as fontes versionadas quando necessário. No Claude Code a adoção não é aprovada aqui: o agente segue para a entrevista, e um "sim" no chat ao `aifw intake request-approval` aprova descoberta, Charter e mapa juntos ([Project Intake](project-intake.md#aprovação)). Como reserva, no seu terminal:

```powershell
aifw adopt approve --by "human:proprietario"
aifw adopt status
aifw intake status
```

A aprovação muda os candidatos descobertos para `confidence: confirmed`, registra humano, data e digest do conteúdo, recompila o mapa e torna a avaliação brownfield atual no intake. Se uma entidade confirmada for editada depois, `adopt status` detecta drift pelo digest e exige novo `apply` + revisão. Se o repositório mudou depois da descoberta salva, os fatos aparecem em `added` e `removed` de `adopt status` (e da avaliação `brownfield-mapping` do intake): antes da aprovação o estado fica `stale` e pede `aifw adopt analyze --write`; depois dela continua `current`, porque a aprovação é um retrato e um arquivo novo não pede outra (ADR-0095).

## 6. Escrever o mapa do projeto

O intake só fica completo com docs/project-blueprint.md preenchido, e a aprovação do Charter exige a conferência dele ([Project Intake](project-intake.md)). O agente lê o código, preenche o que já está decidido e pergunta o que falta ou se contradiz; uma contradição achada no código vira mudança própria. O mapa não conta como fato da descoberta: criá-lo não conta como mudança no repositório.

## O que é automático e o que não é

Automático e factual:

- estrutura, manifests, entrypoints e source roots;
- contratos e arquivos CI;
- ADRs e documentação existente;
- candidatos de catálogo, referências e `PROJECT_MAP` compilado.

Exige evidência/revisão:

- responsabilidade real de cada módulo;
- boundaries e dependências sem contrato/importação verificável;
- owner organizacional;
- fluxo de negócio, dados sensíveis e criticidade;
- decisão de transformar documentação histórica em arquitetura aceita.

O AIFW nunca usa nomes de pastas como autorização para inventar arquitetura. Reexecute `adopt analyze --write` depois de mudanças estruturais relevantes; um novo digest invalida a aprovação anterior até nova revisão.

## Integração com specs

Depois do baseline aprovado, mudanças novas usam `.aifw/changes/active/<id>` e deltas contra `.aifw/specs/current/`. O inventário brownfield diz o que existe; capability specs dizem o comportamento aceito; ADRs explicam por que decisões arquiteturais foram tomadas.
