# Contexto por tarefa e consistência das instruções

O AIFW inventaria documentação existente e detecta referências quebradas. Não grava
nada e não executa comandos encontrados
nos documentos, não conecta a serviços e não considera texto importado como autorização.
Como os outros comandos, rodam na raiz do projeto, achada subindo até o `aifw.yaml`; sem
projeto, pedem `aifw init` (ADR-0075).

## Importação sem reestruturar o projeto

```powershell
aifw context index --json
aifw context check --json
```

O índice lê Markdown em `docs/`, além de README.md, AGENTS.md e CLAUDE.md na raiz, entre os
arquivos que o git considera do projeto (`git ls-files -co --exclude-standard`); sem git,
usa o inventário com a lista fixa de pastas ignoradas.
Dependências, saídas de build e históricos em `archive`/`_archive` ficam fora.
Os dois comandos devolvem o mesmo inventário. Diretórios de skills externos não são
promovidos a regras. Frontmatter é opcional.
Nenhum texto original é modificado.

Não há snapshot nem detecção de alterações (ADR-0076): um `.aifw/context-index.json`
antigo é ignorado e pode ser apagado.

Metadados opcionais:

```yaml
---
depends-on: [../schemas/auth.md, ../decisions/001-auth.md]
sources: [src/auth.ts]
---
```

`depends-on` e `sources` aceitam listas ou strings separadas por vírgulas. Dependências
são documentos de que este depende; fontes são os arquivos que ele descreve. Os dois
precisam existir. Use caminhos explícitos de arquivos, sem glob ou diretório. Outras
chaves do front matter são ignoradas; front matter que não é mapeamento, ou com
`depends-on` ou `sources` malformados, vira `INVALID_METADATA`.

Referências com `docs/`, `src/` ou `.aifw/` partem da raiz. Outros caminhos são relativos
ao documento, com fallback para `docs/` e raiz; `../` é sempre relativo ao documento.
Links externos não são acessados. Links Markdown, definições de links por referência
e caminhos literais em crases são conferidos. Um link Markdown escrito entre crases é
exemplo e não conta. Blocos de código, padrões e placeholders não são contratos.
Um link só precisa ficar dentro da raiz e existir (arquivo ou pasta); um link que começa
com `/` parte da raiz, como nos hosts de código. Dependências e fontes seguem a regra estrita
abaixo. Front matter sem o `---` de fechamento é
tratado como corpo do documento. Fragmentos `#ancora` e Markdown complexo não são validados.

Arquivos `.env*`, chaves privadas, caminhos externos e links simbólicos são rejeitados.
Cada documento tem limite de 1 MB. A saída contém caminhos, dependências e fontes, sem
corpos de documentos. O filtro não substitui um scanner de segredos;
revise metadados antes de compartilhar um índice.

## Consistência

`check` só confere que as referências existem. Dependências não declaradas e
contradições semânticas exigem revisão humana.

## Gates e CI

Acrescente este gate opcional ao conjunto existente quando fizer sentido:

```yaml
- id: context-integrity
  enforcement: hard
  levels: [L1, L2, L3]
```

O gate verifica as referências, como `aifw context check`. Quando falha, o resumo traz a
contagem por código (`BROKEN_REFERENCE x2`) e os cinco primeiros caminhos, com o alvo do
link; `aifw context check --json` dá a lista inteira.
Esse gate não é ativado automaticamente.

Em `validate`, gates hard/human exigem status `pass`;
`skipped`, estados desconhecidos e avisos não aprovam.

Nos novos comandos, 0 indica verificação sem achados, 1 indica entrada/execução inválida
e 2 indica achados ou pendência.
