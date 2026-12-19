# Proposal — Bugs da CLI, specs, adoção e contexto (auditoria geral, etapa 2)

## Intent

A auditoria geral de 2026-12-18 provou bugs fora do caminho do hook: a CLI responde "nada aqui" numa subpasta, a validação de specs aceita o que devia barrar, a adoção apaga a revisão humana, o `secrets scan` responde `pass` para o que não leu. A etapa 1 (PR 55, ADR-0074) corrigiu o caminho do hook. Esta mudança corrige o resto que já tem correção clara e não depende de decisão da pessoa.

Os achados têm id (`cli-2`, `adopt-1`...). O detalhe de cada um (evidência, cenário reproduzido, correção sugerida) está no relatório da auditoria e no arquivo de achados que o orquestrador passa a quem executa.

## Scope

1. Raiz do projeto: a CLI sobe até o `aifw.yaml` como o hook; sem raiz, erro claro; `init` não cria projeto dentro de outro (cli-2).
2. Códigos de saída: bloqueio verificado sai com 2, erro de uso com 1, como a doc já diz (specs-11). Mensagem de aprovação recusada no Windows diz qual terminal usar (win-12).
3. Validação de specs: delta sem operação e id já usado nas specs aceitas bloqueiam; a checagem de seção do artefato ignora o título H1 e aceita conteúdo em subtítulo (specs-3, specs-6, specs-7).
4. Gates: o timeout mata a árvore de processos; o `validate` não repete `human-approval` nem manda rodar o comando que acabou de rodar (specs-4, specs-12).
5. YAML: o que `write_yaml` grava como texto volta como texto (sec-3).
6. Impasse: tentativa com sucesso resolve o caso mesmo repetindo a estratégia; caso resolvido recusa tentativa com código próprio (specs-8, parte).
7. `secrets scan`: lê arquivo grande e as pastas das mudanças; com `--history` sem git, erro em vez de `pass` (sec-11).
8. Adoção: `adopt status` acusa `stale` quando o repositório mudou; `adopt apply` só acrescenta e preserva a revisão e a aprovação; a descoberta usa a visão do git, um Component por pasta, e manifest ilegível vira pendência em vez de derrubar a análise (adopt-1, adopt-2, adopt-4, adopt-5, adopt-10).
9. Intake e init: `intake set` grava o texto como a pessoa escreveu; `init --existing` aceita projeto que já tem os READMEs do scaffold; `.gitignore` ilegível falha antes de gravar qualquer coisa (adopt-3, adopt-7, cli-8).
10. Contexto: link legítimo não bloqueia, o achado nomeia o alvo, o gate diz por que falhou e o fim de linha não muda o hash (adopt-8, adopt-9, parte).
11. Claude Code: `claude check` acusa skill e subagente diferentes do template; `enable` não apaga hook do usuário; `settings.json` com formato estranho dá erro claro e não derruba o `doctor` (cli-1, cli-5, cli-7).
12. Build e referência: o build limpa `build/lib` antes de copiar; o gerador da referência da CLI não depende de largura nem de cor (cli-3, cli-9).
13. Avaliador: documentação não levanta sinal de autenticação ou deploy pelo caminho; o texto dos revisores por gatilho segue a cascata; `author` não chama o `aifw-security` (assess-8, assess-11).
14. ADR-0075, CHANGELOG e docs alinhados, inclusive os cinco pontos em que a doc contradiz o código (cli-12).

## Non-goals

- Decisões da pessoa, que ficam para a etapa 3: revisão `reprovado` em projeto novo (specs-10), intake e adoção deste repositório (adopt-6), base do piso de risco do diff (assess-4), drift de documento derrubando o gate (adopt-9, parte), tentativa inconclusiva contar no limite do impasse (specs-8, parte), assinatura de commit e próxima ação do intake (sec-5, adopt-12), modo `shadow` (assess-10).
- Sobras no caminho do hook (sec-4, sec-6, sec-7, sec-12, hooks-6, hooks-12, win-8, win-10, win-11), fatos da descoberta fora de Node, Flutter e pyproject (adopt-11), cadeia de dependências (cli-10) e flags mortas (cli-11).
- Dividir `hooks.py`, mover assets para o pacote, comandos novos (etapa 4).
- Endurecimento contra agente malicioso (ADR-0034, ADR-0037).

## Acceptance

- A1. Numa subpasta de um projeto com mudança ativa, `aifw spec list` lista a mudança e `aifw impasse open` grava na raiz. Fora de projeto, `aifw spec list` sai com 1 e `NOT_READY` citando `aifw init`. `aifw init` dentro de um projeto sai com `POLICY_CONFLICT` e não cria nada. `init`, `doctor`, `template list`, `claude install` e `--version` continuam rodando fora de projeto.
- A2. `aifw spec status <id> --set ready` com bloqueio e `aifw spec archive <id>` de mudança não pronta saem com 2. Mudança inexistente sai com 1.
- A3. Delta com `added`, `modified` e `removed` vazios: `spec validate` bloqueia. Delta que acrescenta um id de requisito ou de cenário que já existe em outra capability aceita: bloqueia. Delta que modifica o próprio requisito: passa.
- A4. Mudança L2 com "rollback" no título e `## Risks and rollback` preenchido: `validate --change` não acusa `artifact:rollback`. Com conteúdo só em `### Passo 1` abaixo de `## Approach`: passa. Com a seção vazia: bloqueia.
- A5. Gate cujo comando deixa um processo neto vivo: `run_command(..., timeout=2)` volta em menos de 6 s com `ok` falso.
- A6. `aifw validate --level L3` sem aprovação lista um só `human-approval`. `aifw validate --change <id>` sem `independent-review.md` diz que o arquivo está ausente.
- A7. `write_yaml` e `read_yaml` de `12e4567`, `08`, `0o17` e `1e5` devolvem os mesmos textos. Um caso de impasse com evidência `12e4567` continua legível.
- A8. Tentativa igual à anterior com `--outcome success`: caso `RESOLVED` e a tentativa gravada. Tentativa em caso `RESOLVED`: erro `NOT_READY`.
- A9. Arquivo de mais de 1 MB com uma chave no fim e chave em `.aifw/changes/active/<id>/evidence/`: o scan acha as duas. `secrets scan --history` fora de git: erro, não `pass`.
- A10. Projeto com adoção aprovada: criar um manifest novo e apagar um ADR faz `adopt status` responder `stale` com a lista. Duas análises seguidas sem mudança dão o mesmo digest.
- A11. `adopt apply` depois da revisão, sem nada novo: descrição, owner, relações e aprovação intactos. Com candidato novo: só ele entra. Entidade `manual` com o mesmo id: pulada, sem erro. Descoberta com fonte apagada: listada.
- A12. A descoberta não lista nada de `.claude/worktrees` nem do que o `.gitignore` ignora. `package.json` e `pyproject.toml` na mesma pasta dão um Component. Duas pastas com o mesmo slug: erro com os dois caminhos. `pubspec.yaml` com `dependencies:` vazio e `package.json` inválido: a análise termina e registra a pendência.
- A13. `aifw intake set --field problem --value "ver issue #123: reduzir de 3 dias para 1 hora"` grava o texto inteiro.
- A14. `aifw init --existing` num projeto com `docs/adr/README.md` conclui e não sobrescreve o arquivo. `.gitignore` em UTF-16: `init` e `claude enable` falham com mensagem que nomeia o arquivo, sem ter criado nada.
- A15. `context check` com link para `.env.example`, `/docs/guide.md` e `dist/app.js` existentes: `pass`. Link quebrado: `BROKEN_REFERENCE` com o alvo. Link dentro de crase: ignorado. O resumo do gate `context-integrity` traz os códigos e os caminhos. O mesmo texto em CRLF e LF tem o mesmo hash.
- A16. Template da skill muda com a mesma versão: `claude check` acusa. Hook do usuário na mesma entrada do `aifw-hook`: continua depois do `enable`. `settings.json` com `"hooks": null`: erro `POLICY_CONFLICT` sem traceback, e o `doctor` termina o relatório.
- A17. `python scripts/generate_cli_reference.py --check` passa com `COLUMNS=200` e com `FORCE_COLOR=1`. Um `build_py` com `build/lib/aifw/resto.py` antigo não leva o arquivo para o pacote.
- A18. Só `docs/security.md` alterado: o piso do diff é L0. `CONSTITUTION.md` alterado: continua L3. Em L1 CRITICAL o contexto lista só o `aifw-security` como revisor. `src/AuthorCard.tsx` não chama o `aifw-security`; `src/auth/login.py` chama.
- A19. Suíte inteira verde em Windows e Linux; `ruff check` e `ruff format --check` limpos; `aifw validate --change audit-cli-specs-adoption --write` sem bloqueio.
