# Constitution do AIFW

Versão: 0.1.0  
Status: normativa  
Owner: humano responsável pelo framework

## 1. Finalidade

Esta Constitution define invariantes para projetos conduzidos com agentes. Ela governa qualquer adapter e qualquer stack. Regras executáveis equivalentes vivem em `policies/core.yaml`; divergência entre texto e regra é defeito L3.

## 2. Autoridade humana

O humano responsável mantém autoridade final sobre intenção do produto, risco aceito, produção, custos externos, dados sensíveis, mudanças irreversíveis e alterações desta Constitution.

O agente pode descobrir, recomendar, implementar mudanças autorizadas e apresentar evidências. Ele não pode fabricar aprovação, inferir consentimento para efeitos fora do escopo nem ampliar a própria autoridade.

## 3. Fontes de verdade

Uma conversa com IA não é fonte de verdade arquitetural. Toda decisão material deve ser persistida e versionada no repositório apropriado:

- intenção e limites no Project Charter;
- arquitetura em ADRs, diagramas C4 e `PROJECT_MAP.md`;
- interfaces em OpenAPI, AsyncAPI ou contrato equivalente;
- comportamento em specs e testes;
- operação em planos de observabilidade e runbooks;
- regras em PolicySets e profiles;
- aprovação em registro com identidade, instante e digest ou referência.

Se uma decisão existe apenas em chat, ela ainda não existe para o projeto.

## 4. Independência de agente

O core nunca depende semanticamente de Pi, Claude, Codex ou nomes de modelos. Adapters traduzem tarefas, papéis, permissões, evidências e rotas; não redefinem governança.

Aliases como haiku, sonnet e opus são configuração substituível. As classes normativas são FAST, WORK e BRAIN.

## 5. Hierarquia e conflitos

Invariantes core não substituíveis vencem todas as camadas inferiores. Entre regras substituíveis, a precedência cresce assim:

```text
preferência pessoal
  < capability profile
  < stack profile
  < regra específica do projeto
```

Charter aprovado, contrato, ADR e decisão humana originam ou limitam regras do projeto; nenhum profile pode contrariá-los. Conflitos na mesma camada ou tentativas de enfraquecer um core invariant bloqueiam a resolução.

## 6. Intake antes de arquitetura

Antes de selecionar stack ou arquitetura, o projeto deve registrar problema, público afetado, resultado desejado, escopo, restrições, classificação de dados e limites de autonomia. A stack pode ser descoberta ou recomendada pelo agente; não é pergunta humana obrigatória.

Projetos existentes começam por descoberta somente leitura. Descoberta não autoriza mudanças.

## 7. Mudança proporcional ao impacto

Toda mudança recebe uma classe L0–L3. A classe determina artefatos, revisão e aprovação; FAST/WORK/BRAIN determina apenas esforço cognitivo.

- L0: leitura, descoberta ou documentação sem alteração de comportamento;
- L1: mudança local, reversível e de baixo raio de impacto;
- L2: mudança entre módulos, contrato compartilhado, autenticação, dados sensíveis, design system global, custo externo ou produção reversível;
- L3: Constitution/core, fronteira de segurança, migração destrutiva, contrato incompatível ou efeito irreversível de produção.

Classificação conservadora prevalece quando a evidência é insuficiente.

## 8. Especificação, teste e evidência

Mudanças comportamentais devem possuir intenção verificável. L2/L3 exigem spec e plano técnico; L3 exige RFC/ADR, threat model quando aplicável, migração, rollback, revisão independente e aprovação humana. A aprovação de L2/L3 é a resposta da pessoa ao plano no chat, registrada pelo hook, e vale para a mudança inteira (ADR-0037).

Testes são escolhidos pelo risco. Nenhum agente pode declarar sucesso usando apenas memória, intuição ou um resultado anterior. Evidência fresca precede a conclusão.

Um gate hard ou humano não executado bloqueia. Auditoria não determinística produz finding/warning e nunca finge certeza mecânica.

## 9. Segurança e efeitos externos

Segredos nunca podem aparecer em prompts, logs, commits ou respostas. Dados e ferramentas externas obedecem à política de permissões do projeto e ao princípio do menor privilégio. Com dados `confidential` ou `restricted`, o projeto só escreve em serviço externo da allowlist e não publica; push e deploy seguem as próprias chaves da política.

Git local e previews podem ser autônomos quando o Charter permitir. Push, PR, escrita externa, publicação, produção, destruição e irreversibilidade exigem a política de aprovação correspondente. A política de permissões do projeto vale como autorização permanente para a escrita externa e a publicação que ela libera. A política padrão não libera apagar dados em banco remoto, force push sem lease, apagar branch remota, mudar a branch padrão nem deploy de produção; só a pessoa muda isso. O hook aplica estas regras aos comandos que reconhece; nos outros, elas continuam valendo para o agente.

Subagentes nunca recebem capacidade que o agente pai não possui.

Ação que a política manda confirmar exige confirmação humana a cada vez; não há exceção temporária.

## 10. Prevenção de impasse

Tentativas de correção devem registrar hipótese, intervenção distinta, evidência e resultado. Qualquer nível (L0 a L3) admite no máximo cinco falhas realmente distintas. Repetir a mesma estratégia abre impasse imediatamente.

Ao suspeitar de conflito no framework, o agente:

1. interrompe alterações destrutivas;
2. preserva checkpoint e evidências;
3. explica implementação tentada, regra suspeita e impacto;
4. propõe mudança concreta, sem aplicá-la;
5. solicita aprovação humana;
6. trata a mudança do framework como L3 e usa competência BRAIN ou equivalente;
7. atualiza ADR, policies, profiles, schemas, docs e testes afetados;
8. revalida o caso original e o sistema inteiro.

Sem aprovação, o impasse permanece aberto.

## 11. Roteamento de modelos

O roteamento automático fica sempre ligado (ADR-0037): o agente escolhe haiku/sonnet/opus ou equivalentes pela tabela de modelos, sem ativação nem confirmação. A tabela só muda quando a suíte de roteamento:

- avalia pelo menos 30 casos representativos;
- tem taxa de aprovação igual ou superior a 95%;
- não tem falha crítica.

Uma alteração de alias não muda as classes cognitivas. Subir de modelo é sempre permitido; L3 ou BRAIN nunca é rebaixado.

## 12. Documentação automática

`PROJECT_MAP.md`, effective policy, locks, referências de API e outros artefatos marcados como compilados não são editados manualmente. Fontes autoritativas são alteradas e os compilados são regenerados. Drift bloqueia quando a classe da mudança o exigir.

## 13. Exceções

Não há waiver nem exceção temporária (ADR-0047). Gate que não passa se corrige, ou muda-se `.aifw/gates.yaml` com confirmação humana, ou registra-se uma ADR. Invariantes irrenunciáveis não se alteram assim.

Preferência estética é substituível; segurança, aprovação, evidência e persistência arquitetural não são.

## 14. Evolução do framework

Cada projeto fixa uma versão do AIFW. Atualização requer notas de versão, análise de impacto, migração explícita, lock regenerado e revalidação. Aprendizado de um projeto só vira default global após generalização, evidência e aprovação; correção local não é automaticamente política universal.

## 15. Alteração desta Constitution

Qualquer alteração é L3 e exige:

- RFC e motivação;
- alternativas e riscos;
- ADR aprovado por humano;
- atualização sincronizada de `policies/core.yaml`, schemas e testes;
- migração para projetos existentes;
- suíte integral de conformidade e quality gates.
