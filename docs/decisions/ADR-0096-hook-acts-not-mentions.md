# ADR-0096: O hook nega a ação, não a menção

- Status: accepted
- Date: 2026-12-26
- Impact: L2
- Change: `hook-less-strict`, PRAC-62
- Altera: ADR-0025 (aprovação dentro de texto de `os.system` ou `subprocess` num script deixa de ser negada pelo hook; veja os riscos aceitos), ADR-0037 e ADR-0063 (código que monta uma mensagem), ADR-0038 (escrita dos revisores), ADR-0054 (o que conta como escrita no núcleo fixo) e ADR-0072 (o revisor também grava fora do projeto pelo shell, não só pela ferramenta Write)

## Contexto

De 11 a 25/12 o hook negou 340 chamadas. Quase todas vieram de três regras: revisores (182), aprovação no lugar da pessoa e arquivos protegidos. Na reavaliação de 25/12, 37 das 39 recusas por arquivo protegido que restavam só liam ou citavam o arquivo, e em nenhuma das recusas por aprovação se viu tentativa de aprovar.

## Decisão

- Arquivo protegido conta só como destino de uma escrita. Uma cópia com parênteses ou comando embutido conta inteira, porque o hook não sabe onde ela grava.
- Aprovação conta como comando direto ou como chamada de função em código Python, não como texto.
- Revisor grava fora do projeto. Dentro dele, a escrita legível, o commit, o push, a instalação e a escrita externa seguem negados, e a sessão principal compara o projeto antes e depois.
- `[` e `[[` contam como leitura.
- `git fetch` de revisor no projeto só segue quando não reescreve referência local (sem `src:dst`, `--force`, `--prune-tags`, opções de profundidade, `--update-head-ok` ou `--refmap`).
- O `cd` só vale como certo na corrente de `&&` que vem depois dele, ou em `cd X || exit`; fora disso valem a pasta de antes e a nova.
- O modelo decisor não julga comandos: teria limite de uso, atraso e envio de comandos para fora da máquina.

## Riscos aceitos

- Um script pode forjar a resposta da pessoa sem o hook ver.
- A CLI não é uma segunda barreira garantida: ela recusa a aprovação quando há `CLAUDECODE` ou quando a entrada não é um terminal, e um script que roda `aifw spec approve` num pseudoterminal, sem essa variável, passa também por ela.
- Uma mudança indevida de um revisor por destino que o hook não resolve (variável sem valor, código Python ou JavaScript) é percebida depois, não impedida.
- Uma cópia com `|` ou `;` dentro do comando embutido (`cp $(echo hook | cat) .git/hooks/pre-commit`) não é vista. A regra anterior também não a via.
- Do `foreach` do PowerShell, o hook lê a lista escrita numa linha só e separada por vírgula. Com `;`, em várias linhas ou vinda de um comando, o destino conta como não resolvido.

## Reversão

Reverter o PR. Não há dado nem configuração a migrar.
