# Mapa do projeto

## Produto

O AIFW é um plano de controle para desenvolver software com agentes de IA. Ele guarda decisões, limites de autonomia, specs e evidências em arquivos do repositório e faz o agente segui-los. É para quem conduz projetos com agentes, mesmo sem ser especialista, e é usado hoje pelo próprio dono, um usuário só. O detalhe está no Charter.

## Funcionalidades e ordem de entrega

Já entregue (v0.5.0): intake com Charter e mapa do projeto, adoção de projeto existente, ciclo de specs com archive, quality gates, prevenção de impasse, hook de permissões do Claude Code, avaliador de tarefas com cascata de subagentes, fluxo com a Multica (Merger) e atualização automática no PC do usuário.

A seguir, nesta ordem:

1. Confiabilidade do que já existe: `make` sem confirmação, salvo publicação e deploy (PRAC-56), e o que as auditorias acharem.
2. Funcionalidade nova só quando o uso mostrar a falta. Não há lista fechada.

## Dados

- Tudo fica em arquivos do repositório governado: `aifw.yaml`, `.aifw/`, `docs/`. Não há banco nem servidor próprio.
- Fora do git, só na máquina: registros das sessões (`.aifw/runs/`) e das avaliações (`.aifw/assessments/`).
- O texto de cada pedido vai ao avaliador (OpenRouter) depois de apagar segredos. O diff das mudanças vai ao modelo externo dos revisores (Gemini).
- Segredos nunca são lidos pelo agente nem guardados como evidência.

## Tecnologia e arquitetura

- Python 3.11 ou superior, sem Node.js. Dependências de produção: PyYAML e jsonschema.
- Uma CLI (`aifw`) e um hook (`aifw-hook`) sobre o mesmo núcleo, em `python/aifw/`.
- Contratos em YAML e JSON com JSON Schema; o Markdown gerado é apresentação.
- O núcleo não depende do agente. O Claude Code é o host de referência, por `templates/claude/`.
- Detalhe em [Arquitetura](architecture.md).

## Padrões

- **Mudanças:** L2 e L3 têm spec, plano aprovado no chat, revisão independente e ADR em `docs/decisions/`.
- **Código:** o menor diff que resolve; `ruff` para lint e formato; comentário só para o porquê.
- **Testes:** `pytest`; uma correção começa por um teste que falha. A suíte passa no Windows e no Linux.
- **Erros:** `AifwError` com código estável. Saída 0 é sucesso, 1 é erro de entrada ou execução, 2 é bloqueio ou pendência.
- **Hook:** protege contra erro do agente, não contra um agente malicioso. Na dúvida, pede confirmação.
- **Idioma:** documentação em português; nomes e mensagens do código em inglês.
- **Visual:** não se aplica, não há interface gráfica.

## Integrações, ambientes e publicação

- **GitHub:** repositório público e CI no Windows e no Ubuntu; os dois checks são obrigatórios na `main`.
- **Multica:** issues do projeto. O agente Merger faz o merge por squash, exceto L3 CRITICAL, que fica com o usuário.
- **Modelos:** OpenRouter no avaliador e Gemini, pelo Antigravity CLI, nos revisores.
- **Ambientes:** Windows é o principal; WSL e Linux são validados à parte. Não há ambiente de produção.
- **Publicação:** não há pacote no PyPI nem release. O usuário instala do repositório com `uv tool install`, e uma tarefa do Windows atualiza a instalação depois de cada merge.

## Riscos e dúvidas em aberto

- O hook lê comandos de shell por regras próprias e sempre haverá formas que ele não reconhece; os limites conhecidos estão nos ADRs.
- O avaliador e os revisores dependem de serviços externos. Sem o avaliador, vale a classificação manual; sem o Gemini, revisa um modelo do Claude.
- Todo PR escreve no topo do `CHANGELOG.md`, o que gera conflito entre trabalhos paralelos.
- Publicar um pacote ou uma versão para outras pessoas: decidir antes de ter um segundo usuário.
