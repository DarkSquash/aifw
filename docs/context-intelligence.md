# Contexto por tarefa e consistência das instruções

O AIFW inventaria documentação existente e detecta referências quebradas e alterações
desde um snapshot. Não executa comandos encontrados
nos documentos, não conecta a serviços e não considera texto importado como autorização.
Como os outros comandos, rodam na raiz do projeto, achada subindo até o `aifw.yaml`; sem
projeto, pedem `aifw init` (ADR-0075).

## Importação sem reestruturar o projeto

```powershell
aifw context index --json
aifw context check --json
aifw context index --write --json
```

O índice lê Markdown em `docs/`, além de README.md, AGENTS.md e CLAUDE.md na raiz, entre os
arquivos que o git considera do projeto (`git ls-files -co --exclude-standard`); sem git,
usa o inventário com a lista fixa de pastas ignoradas.
Dependências, saídas de build e históricos em `archive`/`_archive` ficam fora.
Diretórios de skills externos não são promovidos a regras. Frontmatter é opcional.
Na ausência de `scope`, o título principal serve como resumo do documento.
Nenhum texto original é modificado.

`--write` salva `.aifw/context-index.json` se não houver erros. O snapshot registra
hashes de documentos e fontes declaradas, com o fim de linha normalizado (CRLF e LF dão o
mesmo hash); **não é aprovação semântica**. Após revisar
mudanças reais, gere outro snapshot. Sem snapshot, `check` valida referências, mas
não detecta alterações anteriores.

Metadados opcionais, adaptáveis ao vocabulário do projeto:

```yaml
---
scope: autenticação login sessão
intents: [bugfix, security-review]
depends-on: [../schemas/auth.md, ../decisions/001-auth.md]
sources: [src/auth.ts]
required: false
---
```

`depends-on`, `sources` e `intents` aceitam listas ou strings separadas por vírgulas.
Dependências são documentos obrigatórios; fontes são arquivos cuja alteração exige
revisão. Fontes são comparadas por hash, sem inserir seus corpos na saída. Use caminhos
explícitos de arquivos, sem glob ou diretório.

Referências com `docs/`, `src/` ou `.aifw/` partem da raiz. Outros caminhos são relativos
ao documento, com fallback para `docs/` e raiz; `../` é sempre relativo ao documento.
Links externos não são acessados. Links Markdown, definições de links por referência
e caminhos literais em crases são conferidos. Um link Markdown escrito entre crases é
exemplo e não conta. Blocos de código, padrões e placeholders não são contratos.
Um link só precisa ficar dentro da raiz e existir (arquivo ou pasta); um link que começa
com `/` parte da raiz, como nos hosts de código. Dependências e fontes, que são lidas e
entram no hash, seguem a regra estrita abaixo. Front matter sem o `---` de fechamento é
tratado como corpo do documento. Fragmentos `#ancora` e Markdown complexo não são validados.

Arquivos `.env*`, chaves privadas, caminhos externos e links simbólicos são rejeitados.
Cada documento/fonte tem limite de 1 MB. A saída contém caminhos, metadados filtrados
e hashes, sem corpos de documentos. O filtro não substitui um scanner de segredos;
revise metadados antes de compartilhar um índice.

## Consistência

`check` detecta documentos adicionados/removidos/alterados e mudanças nas fontes e
dependências declaradas desde o snapshot. Mudanças pedem revisão, mas não provam erro
no conteúdo. Dependências não declaradas e contradições semânticas exigem revisão humana.

## Gates e CI

Acrescente este gate opcional ao conjunto existente quando fizer sentido:

```yaml
- id: context-integrity
  enforcement: hard
  levels: [L1, L2, L3]
```

O gate verifica referências e o snapshot, quando presente. Quando falha, o resumo traz a
contagem por código (`BROKEN_REFERENCE x2`) e os cinco primeiros caminhos, com o alvo do
link; `aifw context check --json` dá a lista inteira. Drift de documento continua
derrubando o gate. Versione o snapshot para detectar drift na CI.
Esse gate não é ativado automaticamente.

Em `validate`, gates hard/human exigem status `pass`;
`skipped`, estados desconhecidos e avisos não aprovam.

Nos novos comandos, 0 indica verificação sem achados, 1 indica entrada/execução inválida
e 2 indica achados ou pendência.
