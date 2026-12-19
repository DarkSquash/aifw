# Design — Confiabilidade do hook e da aprovação (auditoria geral, etapa 1)

## Context

O `aifw-hook` roda em toda chamada de ferramenta, com `onFailure: block` no PreToolUse. A auditoria mostrou três classes de defeito no caminho dele:

- desliga em silêncio: `handle` engole exceção de Stop, PostToolUse e UserPromptSubmit; uma linha ruim no JSONL, um commit depois dos testes ou um compact fazem o Stop devolver "nada a bloquear";
- aprova ou rebaixa o que a pessoa não decidiu: `approving()` olha só o começo da resposta; `save_verdict` grava o último veredito, inclusive `unavailable`;
- nega trabalho legítimo: o núcleo fixo casa por pedaço de nome, e a regra de aprovação casa palavras soltas (nesta sessão negou `ls .aifw/runs`, `command -v aifw-hook`, `uv tool list`).

No Windows o hook escreve em cp1252 e o Claude lê UTF-8: todo acento chega quebrado e um caractere fora do cp1252 derruba o processo.

## Approach

Correções pequenas no lugar onde o defeito nasce, cada uma com o teste que falha antes. Três helpers novos em `common.py` matam classes inteiras de defeito, sem camada nova:

- `git(root, *args)`: única chamada de git do pacote. `encoding="utf-8"`, `errors="replace"`, `-c core.quotepath=off`, `stdin=DEVNULL`, timeout; `git_lines(root, *args)` acrescenta `-z` e divide por NUL. Os nove pontos que hoje chamam `subprocess.run(["git", ...])` passam a usá-lo.
- `append_jsonl(file, entry)` e `read_jsonl(file)`: escrita sob trava de arquivo (`msvcrt.locking` no Windows, `fcntl.flock` no POSIX) e leitura por `split("\n")` que pula linha que não é JSON. Usados pelo log da sessão e pelos logs do avaliador. `save_verdict` grava em arquivo temporário e troca com `os.replace`.
- `redact` continua em `context.py`, com uma lista só de padrões: os de `secrets.PATTERNS` mais o padrão por nome. `assessment.decide` chama `redact` no ponto único de saída.

Ordem de execução (cada passo é uma tarefa do `tasks.yaml`):

1. TASK-GIT: helper do git e troca dos chamadores. Mecânico, primeiro para os outros partirem dele.
2. TASK-OUTPUT-LOGS: `main` reconfigura stdout e stderr (`utf-8`, `backslashreplace`); `handle` cobre payload que não é objeto, devolve `ask` com o erro no PreToolUse e grava `HookError` nos outros eventos; JSONL com trava e leitura tolerante. Teste de contrato em bytes por evento, sem `PYTHONIOENCODING`.
3. TASK-STOP: `tree` passa a guardar o `HEAD`; o Stop soma `git diff --name-only <head> HEAD`; `session_start` não regrava a baseline quando o log da sessão já tem uma; caminhos do `git status` resolvidos a partir do topo do repositório; `file_hash` devolve `unreadable` em `OSError`; Stop devolve nada enquanto `awaiting_reply` aponta uma mudança.
4. TASK-APPROVAL: `approving()` por casamento da resposta inteira (cortesia opcional, palavra de aprovação, complemento conhecido, pontuação); `REQUEST_APPROVAL` aceita aspas; `approve_change` apaga o `approval-request.yaml`; `person(root)` calculado antes de apagar o pedido. `REVIEW_VERDICT` com `finditer`, fora de blocos de código e citações, valor seguido só de pontuação até o fim da linha, e qualquer `reprovado` reprova.
5. TASK-ASSESSOR: `save_verdict` fica com o maior de cada eixo quando a sessão já tem veredito `recorded`, e não grava `unavailable` por cima; o contexto avisa "mantido o anterior"; `aifw change assess` explícito substitui. A mensagem que `approving()` aceita não é avaliada. Chamada ao serviço: sem repetir em 4xx diferente de 429, uma repetição só, timeout de 5 s. Os três pontos da CLI que chamam recurso sombra capturam `Exception`. `redact` único.
6. TASK-FALSE-BLOCKS: `control_target` com fronteira de caminho antes do nome; `change.yaml` e `approval.md` só sob `.aifw/changes/`; investigar e corrigir a causa da negação de `ls .aifw/runs 2>/dev/null` (redirecionamento contado como escrita no caminho citado ao lado); a regra de aprovação casa subcomando de aprovação como argumento de uma chamada do `aifw` ou chamada das funções de aprovação num script; `--help` nunca é aprovação; `activate` sai da lista; `git check-ignore` é leitura; chamada direta do hook ganha mensagem própria. `Monitor` entra em `TOOLS` e `SHELL_TOOLS`, e o `claude check` acusa matcher antigo. `MODEL_RANK` trata família desconhecida como topo e ganha `fable`; textos dizem "agente principal".
7. TASK-DOCS: ADR-0074, CHANGELOG, `docs/claude-code.md`, `docs/security.md`, `docs/routing.md`, skill e subagentes do template.

## Decisions

- D1. Veredito só sobe dentro da sessão. Revê o item 2 do ADR-0053 ("o último vence"). Motivo: nesta sessão o pedido saiu L3 CRITICAL e, 22 s depois, um complemento curto gravou L2 FAST; uma piada do usuário gravou L1 FAST. O custo é uma sessão longa ficar no nível mais alto até a pessoa rodar `aifw change assess` ou abrir outra; isso é coerente com "subir pode, descer nunca".
- D2. Aprovação pela resposta inteira. Um falso negativo custa uma pergunta a mais; um falso positivo grava aprovação humana de um plano recusado.
- D3. Falha de handler no PreToolUse vira `ask`, não `deny` nem passagem livre: a pessoa vê o erro e decide.
- D4. Modelo desconhecido conta como topo do ranking. A regra existe para impedir descer; um modelo novo e mais forte não pode ser negado por ela. `fable` entra na tabela acima de `opus`.
- D5. Nada de lista de nomes nova. As correções de falso bloqueio só estreitam casamentos frouxos; o que hoje é negado de verdade (subcomando de aprovação no shell do agente, escrita no núcleo fixo) continua negado, com teste.

## Risks and rollback

- Risco: afrouxar o núcleo fixo ou a regra de aprovação além do falso positivo. Controle: para cada caso liberado há um caso vizinho que continua negado, no mesmo teste parametrizado (A11).
- Risco: trava de arquivo travar o hook. Controle: trava com tentativa limitada (1 s); sem trava, grava do jeito antigo e segue.
- Risco: regra nova de aprovação recusar um "sim" comum. Controle: os casos dos testes atuais continuam passando e a lista de complementos cobre as formas do log real.
- Risco: o helper do git mudar a saída em algum chamador. Controle: troca mecânica, suíte inteira antes e depois.
- Rollback: reverter o commit do PR. Não há migração de dados: os logs antigos continuam legíveis, e veredito, pedido de aprovação e settings mantêm o formato. Quem já rodou `aifw claude enable` roda de novo para ganhar o matcher com `Monitor`.
