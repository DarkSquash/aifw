# Revisão independente — deny-discussion-writes

Seções do `aifw-security` e do `aifw-adversary` devolvidas em paralelo e transcritas aqui pela sessão principal, com o texto condensado.

## Security

Modelo: gemini-4-neon-high; conversation_id: 31c09680-16bc-43b5-9990-e882108f2dc5

**Escopo revisado:** o diff, em especial `item_findings` em `python/aifw/hooks.py`, os testes novos, `permissions.py` (`decide_action`), `shell.py` (`github_write`, `gh`) e a spec.

**Achados provados:** nenhum.

- Com `denied` e `branches`, a escrita com `discussion` cai no `else`, vai a `decide_action`, que confere `denied` antes da allowlist, e continua `deny`, não `ask`.
- A leitura cai no ramo `external-read` e passa; `confidential` e `restricted` seguem como antes.
- A mudança só estreita a exceção: nada que antes era negado passa a rodar.

**Ressalvas (não reprovam):**

1. `gh issue delete`, `gh issue lock`, `gh pr lock`, `gh pr merge`, `gh repo edit` e `gh workflow run` emitem só `git-remote` protegido: com `denied` e `branches` pedem confirmação; com `remoteMutation: autonomous`, o revisor externo aponta que passam. Já era assim; não foi executado.
2. Flags coladas (`gh api ... -fbody=y`, `curl -d'...'`, `curl --request=POST`) e `gh api graphql --input` seriam lidas como leitura. Já era assim; não reproduzido por este revisor.
3. O teste novo não cobre `github` na allowlist com `denied`; pelo código, o bloqueio também vale.

## Adversário

Modelo: gemini-4-neon-high; conversation_id: 05657671-e79c-4623-ac90-4f8abbc01a6e (segunda tentativa; a primeira estourou 300 s sem saída)

**Escopo revisado:** o diff de `hooks.py`, o teste novo, as docs (ADR-0080, nota no ADR-0077, `docs/claude-code.md`, CHANGELOG), a spec e os critérios do `proposal.md`.

**Achados provados:** nenhum. Hook reproduzido numa pasta temporária com `branches` e `denied`:

- Negados com `policy-denies-external-write`: `gh pr create`, `comment`, `review`, `close`, `edit`, `ready`; `gh issue create`, `comment`, `close`; `gh api` com `-f`, `-X PATCH`, `-X DELETE`, `--method=POST`, `-XPOST`; `curl` e `Invoke-RestMethod` POST; `wget --post-data`; variantes com `bash -c`, `&&`, `| cat`, `GH_REPO=` e `gh.exe`.
- Passam como leitura: `gh pr view`, `list`, `checks`, `diff`, `checkout`, `gh issue view`, `gh api` sem campos e `curl` GET.
- Com `allowlist` e `human-approval`, os mesmos comandos continuam passando.

**Ressalvas (não reprovam):**

1. Pré-existente, fora do diff: `gh api .../comments -fbody=y`, `curl -d'{}' ...` e `curl --request=POST ...` são liberados sob `denied`, porque `shell.py` os lê como `external-read`. Fere a letra do requisito; vale uma issue à parte.
2. `gh pr review`, `close`, `edit`, `ready` e `gh issue create` funcionam, mas não têm asserção.
3. Com `denied`, `gh pr merge`, `gh pr update-branch`, `gh issue delete`, `gh issue lock` e `gh pr -R o/r create` pedem confirmação em vez de negar.
4. `gh gist create` é liberado; fora de escopo no proposal.
5. O ADR-0037 criou a exceção de PR e não aponta para o ADR-0080.
6. A condição fica num `elif` que também cobre `external-read`; o teste de `gh pr view` garante a leitura.
