# ADR-0090: O hook só pede o que importa

- Status: accepted; `wrangler deploy --dry-run` deixou de pedir pelo [ADR-0093](ADR-0093-hook-protections.md); o nome de rede em código deixou de depender de `opaqueCode` pelo [ADR-0105](ADR-0105-drop-opaque-and-scope-options.md); excluir a raiz, `.aifw` ou `.claude`, o force push sem lease e o `--force-with-lease` para destino ilegível passaram a ser negados; publicação e escrita externa seguem `externalServices.writes`; comando que só cita segredo roda, pelo [ADR-0108](ADR-0108-hook-allows-or-denies.md)
- Date: 2026-12-24
- Impact: L2
- Change: `ask-only-what-matters`, PRAC-51
- Altera: ADR-0025, ADR-0034, ADR-0037, ADR-0049, ADR-0056, ADR-0072, ADR-0077, ADR-0078, ADR-0081

## Contexto

A pessoa quer confirmar só o que for muito importante. Nas transcrições, 241 confirmações foram respondidas desde 10/12; reavaliadas com o hook daquele dia, 57 ainda pediriam. Simulando esta mudança, sobram 7.

## Decisão

- Com `opaqueCode: allow`, um nome de rede em código Python ou JavaScript não pede.
- Escrita HTTP cujos destinos são todos `localhost` ou `127.0.0.1` não pede. Opção que o hook não conhece (proxy, `--resolve`, `--connect-to`, `-L`, `-K`) mantém o pedido.
- Nos dois casos, só `externalServices.writes: denied` (com `human-approval` também passam) e dados `confidential` ou `restricted` continuam valendo.
- Instalar pacote, programa ou projeto e `git clone` não pedem. A chave opcional `installs` (`allow` por padrão, `ask` restaura) controla; `trustedPackages` só vale com `ask`.
- `git push --force-with-lease` sem outro sinal de força não pede numa branch de trabalho com `remoteMutation: branches`; o destino segue julgado pelas regras de push. Com `destructiveChanges: denied` continua negado.
- Com `commits: allow`, o commit não pede nem é negado pelos outros comandos da linha; cada um segue a própria regra.
- Das exclusões, só pedem a da pasta raiz do projeto, a de uma que a contenha e a das pastas `.aifw` e `.claude` inteiras, do projeto (guardam o núcleo fixo) e da home, e a de qualquer pasta que as contenha. O núcleo fixo citado diretamente continua negado.
- Executor de pacote (`npx`, `uvx`, `npm exec`, `pnpm dlx`, `yarn dlx`, `bun x`, `pipx run`, `uv tool run`) não esconde o que roda: o comando interno é julgado como o direto, então publicação, deploy e merge continuam pedindo. Como o hook não conhece toda opção, a palavra depois de uma opção desconhecida é candidata e a seguinte também; cada candidata é julgada e os itens somam; havendo mais de uma candidata, as escritas de arquivo lidas nelas são descartadas. `firebase-tools` e `netlify-cli` valem como `firebase` e `netlify`. `wrangler deploy` passa a contar como deploy.
- Com `--force-with-lease`, um destino que o hook não resolve (variável, `$(...)`, crase, `%VAR%`, chaves) pede.
- Redirecionar a saída para `/dev/null`, `$null` ou `NUL`, também com `>>` e `&>`, não conta como escrita.
- Passam a pedir: `dart` e `flutter pub ... publish` com opções no meio, `npm x` com `installs: ask` e requisição a localhost com proxy no comando.
- `--force-with-lease` sozinho segue marcado como escrita destrutiva (`lease`), e só é liberado com `remoteMutation: branches`, que julga o destino. Tirar a marca liberaria o push na branch padrão em projetos `autonomous`.

## Riscos aceitos pela pessoa

- Excluir arquivo do AIFW ainda não commitado (uma pasta de plano ativo, por exemplo) não tem volta e deixa de pedir.
- Um pacote malicioso ou com nome errado roda código na instalação sem confirmação do hook; `installs: ask` restaura por projeto.
- Um script que envia dados pela rede roda sem confirmação do hook. Ler segredos segue negado.
- `--force-with-lease` sobrescreve commits remotos da branch de trabalho; o git recusa se o remoto mudou desde o último fetch.

## Consequências

- O executor cujo comando interno o hook não acha conta só como instalação.
- Exclusão por variável, glob composto ou filtro (`find -name '*'`) não é vista.
- Um alvo terminado em `/*` conta como a pasta (`rm -rf .aifw/*`, `.claude/*` e `./*` na raiz pedem). Outros globs (`src/*`, `*` sozinho) e exclusão por código (`shutil.rmtree('.aifw')`) não pedem.
- O hook não distingue citar um nome de rede de usá-lo.

## Alternativa descartada

Ler o código embutido com `ast` para separar uso de citação, reprovada no ADR-0083: comandos deixavam de pedir.

## Reversão

`git revert` do commit de squash, `uv tool install --force .` e `aifw claude enable`. Nenhum dado é migrado.
