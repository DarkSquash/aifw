# Estilo do dono — plano de implementação

> Execução pela cascata do aifw (L2 CRITICAL): `aifw-executor` faz a tarefa; `aifw-security` e `aifw-adversary` revisam em paralelo; depois `aifw-qa`.

**Goal:** os agentes do aifw escrevem código novo no estilo do dono, tirado de um app Flutter do dono, sem o que ele faz de ruim.

**Architecture:** uma skill `my-style` (regras de qualquer linguagem), instalada pelo `aifw claude install` e exigida pelo pacote "Código" da tabela de skills (ADR-0100). Ver `design.md`.

**Tech Stack:** Markdown (skill), Python (`python/aifw/claude.py`), YAML (tabela), pytest.

**Spec:** `.aifw/changes/active/prac-84-estilo-do-dono/design.md` e `specs/skill-gate.delta.yaml`.

## Global Constraints

- Nenhum trecho, nome de tabela, de banco, de cliente ou dado de negócio do app no repositório; exemplos usam nomes neutros (`Cliente`, `Pedido`, `Produto` são termos genéricos e podem aparecer).
- Só regras de estilo pessoal; a arquitetura fica aberta para cada projeto; padrões que foram decisão daquele projeto (provider, módulos com bindings, sufixos EC/VN, extensões de tema, migrações) ficam de fora.
- Identificadores e arquivos em inglês; comentários em português; idioma do texto de tela fica aberto.
- A skill vale para código novo e projetos sem padrão firmado; projeto com padrão próprio segue o dele.
- Idioma da skill: português. Um arquivo `SKILL.md`, menos de 80 linhas.
- Não mexer em `python/aifw/hooks.py`.
- Testes no PC: só `tests_python/test_skill_gate.py`; a suíte inteira é do CI.

## Review Focus

- `aifw claude install` rodado duas vezes não deve duplicar nem quebrar a skill (cópia idempotente).
- A tabela do usuário já existente não é sobrescrita pelo install (REQ-SKILL-GATE-INSTALL continua).
- Um `.dart` em `*/pages/*` exige as skills de "Tela Flutter" e também `my-style` (pacotes somam).
- A skill não pode impor idioma ao texto de tela.
- A skill não pode mandar renomear código existente do aifw.
- `aifw claude doctor`/check não deve passar a reclamar de algo que o install não instala.

---

### Task 1: Skill, instalação e pacote

**Files:**
- Create: `templates/claude/skills/my-style/SKILL.md`
- Create: `docs/decisions/ADR-0110-my-style.md`
- Modify: `python/aifw/claude.py` (`install_command`)
- Modify: `templates/claude/skill-packs.yaml`
- Modify: `docs/claude-code.md` (onde descreve o install e a tabela), `CHANGELOG.md`
- Test: `tests_python/test_skill_gate.py`
- Fora do repositório, depois dos testes: acrescentar o mesmo pacote "Código" em `~/.claude/skill-packs.yaml` do dono, sem mudar mais nada nele.

**Interfaces:**
- Produces: `install_command(home)` passa a devolver também `style=<caminho do SKILL.md instalado>`.

- [ ] **Step 1: testes que falham** em `tests_python/test_skill_gate.py`:
  - `test_install_copies_the_owner_style_skill(tmp_path)`: depois de `install_command(tmp_path)` duas vezes, `tmp_path/.claude/skills/my-style/SKILL.md` tem os mesmos bytes do template.
  - `test_code_pack_requires_the_owner_style(home)`: com a tabela do template e a skill instalada, editar `lib/app/x.dart` e `python/aifw/x.py` sem carregá-la é negado citando `my-style`; reaproveite os fixtures/ajudantes do arquivo (`home`, o jeito que os outros testes simulam edição).
- [ ] **Step 2:** `uv run pytest tests_python/test_skill_gate.py -k "owner_style" -v` → FAIL.
- [ ] **Step 3:** em `install_command`, copiar `templates/claude/skills/my-style/SKILL.md` para `home/.claude/skills/my-style/SKILL.md` (mesmo jeito da skill `aifw`), sobrescrevendo, como já faz com a skill `aifw`. Na tabela do template, depois de "Tela Flutter":
  ```yaml
  - task: Código
    mode: required
    files: ["*.dart", "*.py", "*.ts", "*.tsx", "*.js", "*.jsx", "*.go", "*.kt", "*.java", "*.cs", "*.rs"]
    skills: [my-style]
    note: em projeto com padrão próprio, o padrão dele vence
  ```
- [ ] **Step 4: escrever a skill** (carregue `writing-for-agents`). Frontmatter `name: my-style`, `description:` dizendo que é o estilo de nomes e organização do dono para código novo, em qualquer linguagem. Um arquivo só, menos de 80 linhas. Conteúdo, nesta ordem:

  **Regras**
  1. Escopo: código novo e projeto sem padrão firmado; havendo padrão no projeto, siga-o e não renomeie nada.
  2. Arquitetura e organização de pastas não são regra do estilo: cada projeto usa a mais indicada para ele, decidida no plano ou no mapa do projeto.
  3. Nome termina no papel: `_page`, `_controller`, `_module`, `_repository`, `_service`, `_model`, `_list_tile`; o arquivo segue a classe no formato da linguagem (`customer_detail_page.dart` → `CustomerDetailPage`).
  4. Tudo em inglês: arquivos, pastas, classes, funções, variáveis, widgets, rotas. Comentários em português. O idioma do texto para o usuário (telas, mensagens) não é regra do estilo: siga o projeto ou pergunte.
  5. Imports absolutos do pacote, não relativos.
  6. Vírgula no último argumento e um parâmetro por linha quando a chamada quebra.

  **Fora do estilo (não copie, e por quê)**
  - Domínio em português no nome (`ClientePage` em `customer_page.dart`): tudo em inglês, e arquivo igual à classe.
  - Campos em `snake_case` com `ignore_for_file` para calar o lint: use o padrão da linguagem e converta o nome só na leitura/escrita do banco.
  - Silenciar lint em massa: corrija a causa.
  - `print(e)` no `catch` e função que devolve nulo calado no erro: registre o erro e devolva um erro claro.
  - Camada que só repassa a chamada para a de baixo: crie a camada quando houver regra.
  - Contrato + implementação (`XRepository` / `XRepositoryImpl`) para toda classe: só quando há duas implementações ou o teste precisa trocar uma.
  - Telas ou arquivos de mais de ~400 linhas: quebre em partes na pasta da funcionalidade.
  - Pasta copiada para outra tela, com as mesmas classes duplicadas: reaproveite.
  - Forçar valor que pode faltar (`!`), exceção sem mensagem, listener removido com uma função nova que não remove nada.
  - Sem testes: código novo com regra tem teste.
  - Mensagem de commit vaga ("backup", "atualização"): siga o padrão de commit do projeto.
- [ ] **Step 5: ADR-0110** (carregue `architecture-decision-records`), no formato dos ADRs vizinhos: contexto, decisão (skill + pacote exigido + install sobrescreve), alternativas (CLAUDE.md global; pacote sugerido; regras no AGENTS.md de cada projeto), consequências (custo de uma carga por sessão; padrão do projeto vence).
- [ ] **Step 6:** atualizar `docs/claude-code.md` onde lista o que o install põe e os pacotes da tabela; `CHANGELOG.md` com "Atenção ao atualizar": copiar o pacote "Código" para `~/.claude/skill-packs.yaml`, porque o aifw não a sobrescreve.
- [ ] **Step 7:** `uv run pytest tests_python/test_skill_gate.py -v` → PASS.
- [ ] **Step 8:** acrescentar o pacote "Código" à tabela do dono e conferir com `aifw-skills` que a tabela continua válida (o `SessionStart` lista o pacote).
- [ ] **Step 9: commit** `feat: estilo de código do dono nos projetos novos (PRAC-84)`.
