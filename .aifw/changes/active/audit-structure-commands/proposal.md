# Proposal — Estrutura do hook e comandos novos (auditoria geral, etapa 4)

## Intent

Última etapa da auditoria geral de 2026-12-18. As etapas 1 a 3 (PR 55, 56 e 57; ADR-0074, ADR-0075 e ADR-0076) corrigiram os bugs e cortaram o que não tinha leitor. Ficou para esta etapa o que as três deixaram escrito como "etapa 4": dividir o `hooks.py`, as sobras do caminho do hook e os comandos novos.

Os achados têm id (`sec-4`, `hooks-6`...). O detalhe de cada um está no relatório da auditoria e no arquivo de achados que o orquestrador passa a quem executa.

## Scope

Estrutura, sem mudar comportamento:

1. Dividir o `hooks.py` (1350 linhas, seis trabalhos) em quatro módulos: `hook_control.py` (que arquivo uma chamada escreve, e se ele está no plano ou no núcleo fixo), `hook_roles.py` (revisores, delegação e veredito), `hook_session.py` (log da sessão, Stop, início de sessão e pedido de aprovação pendente) e o `hooks.py`, que fica com a decisão, o hook de pedidos e a entrada. É só mudança de lugar: nenhuma função muda de corpo. Os módulos novos entram em `orchestration.sessionPaths` do `.aifw/permissions.yaml` deste repositório, na lista de arquivos sensíveis do avaliador, no catálogo e no texto do `aifw-security`.

Sobras do caminho do hook:

2. `externalServices.writes: denied` nega a escrita em qualquer serviço externo, da allowlist ou não (sec-4).
3. `dataClassification` com valor desconhecido no `aifw.yaml` vale como `restricted` para o hook e para o avaliador, e o motivo diz isso (sec-7).
4. `tasks.yaml` ilegível numa mudança aprovada mantém a regra de orquestração e de escopo, com plano vazio (hooks-6).
5. No Windows, caminho no formato do Git Bash (`/c/...`, `/tmp/...`) é resolvido antes das checagens de arquivo do hook (win-8).
6. Num worktree, editar o arquivo `.git` ou um caminho com a pasta `.git` fora da raiz é negado como o `.git/` da raiz (win-10).
7. Mensagens e comentários que ainda dizem que arquivo de controle pede confirmação são corrigidos, e a lista `CONTROL` vira o que ela é, a nota do `runs show` (sec-12, hooks-12). O cálculo repetido do caminho editado passa a usar uma função só.
8. O início de sessão apaga também os vereditos de sessão com mais de 30 dias, como já faz com os logs.

Comandos novos:

9. `aifw hook explain`: mostra a decisão do hook para uma chamada (permitir, perguntar ou negar), os motivos e a classificação de cada parte, sem executar nada e sem gravar no log.
10. `aifw claude disable`: desfaz o `enable` (hooks do AIFW, skill, subagentes e as chaves do headroom), mantendo os hooks da pessoa e as cópias que ela editou. Não mexe nos hooks do graphify: mostra o comando para a pessoa tirar. É comando da pessoa: a CLI só aceita no terminal dela e o hook nega no shell do agente.
11. `aifw impasse decide --reject` grava a rejeição humana e mantém o caso aberto; `aifw impasse close` encerra um caso por decisão humana. Os dois são comandos da pessoa. `aifw impasse open` com id repetido dá erro limpo.

Versão e documentação:

12. O número da versão fica só no `pyproject.toml` e no `__init__.py`, amarrados por um teste; testes, `verify_wheel.py` e CI deixam de repetir o número.
13. ADR-0077, CHANGELOG, docs, skill e catálogo alinhados; referência da CLI regenerada.

## Non-goals

- Mover os assets (`schemas/`, `templates/`, `profiles/`, `policies/`, Constituição) para dentro do pacote e apagar o `setup.py`: mexe em centenas de referências e nas regras de risco por caminho, e o bug que motivou a ideia (cli-3) já foi corrigido com uma linha na etapa 2.
- Caminho rápido para leituras no hook: medido nesta etapa, uma chamada custa cerca de 290 ms, dos quais 120 ms são a subida do Python e 100 ms os imports; o caminho rápido pouparia uns 50 ms e criaria um segundo caminho de decisão para manter.
- Suíte mais rápida ou reorganizada por módulo: são 1819 testes em 260 s, nenhum passa de 3,4 s. O ganho real é rodar em paralelo (`pytest-xdist`), que é dependência nova e pede decisão do dono.
- `.gitattributes` no `init`, subir o nível quando a confiança do avaliador é baixa, saúde da governança no `doctor` e enxugar docs: sem defeito reproduzido ou já cobertos por `intake status` e `adopt status`.
- Declarar `referencing` como dependência (o `jsonschema` já o exige, e declarar muda o `uv.lock`), fixar as actions do CI por hash (cli-10) e limpar os donos de pedido de aprovação antigos (um arquivo pequeno por mudança, e a ausência dele tem significado para o hook).
- Emendar a Constituição ou `policies/core.yaml`, que ainda citam effective policy.
- Reaprovar o Charter e refazer a adoção deste repositório: aprovações da pessoa, no terminal dela.
- Endurecimento contra agente malicioso (ADR-0034, ADR-0037): nenhuma lista de nomes nova.

## Acceptance

- A1. Depois da divisão, toda função e constante de nível de módulo do `hooks.py` da `main` existe em um dos módulos do hook com o mesmo corpo, e a suíte passa sem mudança nos testes além de import. `aifw-hook` e `python -m aifw.hooks` continuam sendo a entrada. Nenhum módulo novo importa o `hooks.py`.
- A2. Um diff em qualquer módulo do núcleo do hook aciona o `aifw-security`, e a sessão principal deste repositório pode editar cada um deles com uma mudança aprovada ativa.
- A3. Com `externalServices.writes: denied`, a escrita num serviço da allowlist e num de fora é negada, com o motivo da política. Sem `denied`, o serviço de fora continua pedindo confirmação.
- A4. `dataClassification: confidencial` (valor fora da lista) no `aifw.yaml`: o avaliador não envia o pedido, e o hook trata o projeto como `restricted`; o motivo cita o valor inválido.
- A5. Mudança aprovada com `tasks.yaml` ilegível: a sessão principal continua sem poder editar arquivo do projeto, e com `changeScope: ask` a edição fora do plano continua pedindo.
- A6. No Windows, `rm -rf /c/<raiz>/.aifw` pede confirmação como `rm -rf .aifw`, e um script em `/tmp/x.py` é lido pelo hook no diretório temporário. Em Linux o caminho não é alterado.
- A7. Num worktree, `Edit` no arquivo `.git` da raiz e em `<principal>/.git/hooks/pre-commit` é negado como núcleo fixo.
- A8. Um veredito de sessão com mais de 30 dias some no início de sessão; um mais novo fica.
- A9. `aifw hook explain` devolve `deny` com o motivo para um comando de aprovação, `ask` para `git push origin main` e `allow` para `git status`, não cria nem altera arquivo, e aceita a entrada por arquivo.
- A10. `aifw claude disable` no shell do agente é negado pelo hook e recusado pela CLI. No terminal da pessoa: os hooks do AIFW saem de todos os eventos, um hook da pessoa na mesma entrada fica, a skill e os subagentes intactos são apagados, uma cópia editada fica e é listada, e as chaves do headroom gravadas pelo `enable` saem. `aifw.yaml` e `.aifw/` não mudam. `aifw claude enable` depois restaura tudo.
- A11. Caso em `HUMAN_REVIEW`: `impasse decide --reject` volta a `OPEN` com a decisão gravada, e as edições continuam congeladas. `impasse close` leva um caso ainda não resolvido a `RESOLVED`, com quem fechou e o motivo, e descongela. Os dois são negados no shell do agente. `impasse open` com id repetido sai com erro do AIFW, sem traceback.
- A12. O número da versão aparece só em `pyproject.toml` e `python/aifw/__init__.py` entre código, testes, scripts e CI; um teste falha se os dois divergirem.
- A13. Suíte completa passando no Windows e no Linux, `ruff check` e `ruff format --check` limpos, `aifw context check`, `aifw map check` e `aifw secrets scan` passando neste repositório, e `docs/cli-reference.generated.md` atualizado.
