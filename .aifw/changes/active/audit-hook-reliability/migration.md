# Migração — audit-hook-reliability

Não há migração de dados nem de formato de arquivo.

- Logs JSONL antigos (`.aifw/runs/*.jsonl`, `.aifw/assessments/*.jsonl`) continuam legíveis; linhas ruins passam a ser puladas.
- `.aifw/runs/verdicts/<sessão>.json` e `approval-request.yaml` mantêm o formato.
- Entrada nova no log da sessão: `tool: HookError`. Leitores antigos ignoram entradas que não conhecem.
- A baseline do Stop ganha o campo `head`; uma entrada antiga sem ele vale como hoje.

Passo manual depois de atualizar a ferramenta (`git pull`, `uv tool install --force .`): rodar `aifw claude enable` em cada projeto habilitado, para o `settings.json` ganhar o matcher com `Monitor`. Sem isso tudo continua funcionando como antes, só o `Monitor` segue fora do hook, e o `aifw claude check` avisa.

Mudança de comportamento que a pessoa nota:

- uma resposta com texto além da aprovação ("sim, e também...") não aprova mais: o agente pergunta de novo;
- o veredito do avaliador não desce dentro da sessão; para rebaixar, `aifw change assess` ou sessão nova.

Reversão: reverter o commit. Nada precisa ser desfeito nos projetos.
