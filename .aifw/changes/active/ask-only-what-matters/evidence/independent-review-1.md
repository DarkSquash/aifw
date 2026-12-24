# Revisão independente, rodada 1

Base da revisão: commit 9dcbb2a contra 4140ea0. Os dois revisores rodaram em paralelo.

## Security

Modelo: gemini-4-neon-high; conversation_id: 4963c761-574d-43de-9045-0be5fcc9c628

Achados provados (main pedia ou negava; branch rodava):

1. Alta. Opção com valor que o hook não conhece esconde o comando do executor: `uvx --color never twine upload dist/*`, `npx --location project vercel --prod`, `pipx run --backend uv twine upload dist/*`, `uvx -w requests printenv`.
2. Alta. Opção entre `uv tool` e `run`: `uv tool -q run twine upload dist/*`.
3. Média. Pacote com nome diferente do binário: `npx firebase-tools deploy`, `npx netlify-cli deploy --prod`.
4. Média. `git push --force-with-lease origin feat/x` com `destructiveChanges: denied` passava de negado a liberado.
5. Baixa. `dart pub -C packages/app publish --force` e `flutter pub -v publish` contavam só como instalação.

Ressalvas: exclusão da pasta `.aifw` por variável, glob composto ou `find -name '*'`; `writes: human-approval` com rede em código (spec e código divergem); `curl -w @.env` para localhost (falha anterior na detecção de segredo); lease com `--repo` ou abreviações; proxy por `export`; redirecionamento do `irm`.

Resultado: reprovado

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 9a9a0629-8207-45dc-9ece-734d419a1bc7

Achados provados:

1. Alta. Executor esconde publicação e deploy: `uvx -w keyring twine upload dist/*`, `uvx 'twine>=5' upload dist/*`, `uvx twine[keyring] upload dist/*`, `npx -yp cowsay npm publish`, `pnpm dlx -C apps/web vercel --prod`.
2. Média-alta. `--force-with-lease` fura `destructiveChanges: denied`, também na main.
3. Média. `rm -rf ~/.claude` deixou de pedir.
4. Média. Rede em código e localhost passam com `externalServices.writes: human-approval`, e o delta dizia "escrita externa liberada".
5. Baixa. Localhost sem esquema (`curl -X POST localhost:3000/a`) e com `> resp.json` continuam pedindo.

Ressalvas: opção global antes do subcomando do executor (`npm -y exec`, `uv -q tool run`); `npm x` com `installs: ask`; proxy por `export`; `rm -rf ./*/`; redirecionamento do `irm`; caixa em `.AIFW` no macOS.

Resultado: reprovado
