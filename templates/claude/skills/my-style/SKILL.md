---
name: my-style
description: Estilo de nomes e organização do dono para código novo, em qualquer linguagem. Use ao criar ou editar código.
---

# Estilo de código do dono

## Regras

1. Escopo: código novo e projeto sem padrão firmado. Havendo padrão no projeto, siga-o e não renomeie nada.
2. Arquitetura e organização de pastas não são regra do estilo: cada projeto usa a mais indicada para ele, decidida no plano ou no mapa do projeto.
3. O nome termina no papel: `_page`, `_controller`, `_module`, `_repository`, `_service`, `_model`, `_list_tile`. O arquivo segue a classe no formato da linguagem (`customer_detail_page.dart` → `CustomerDetailPage`).
4. Tudo em inglês: arquivos, pastas, classes, funções, variáveis, widgets, rotas. Comentários em português. O idioma do texto para o usuário (telas, mensagens) não é regra do estilo: siga o projeto ou pergunte.
5. Imports absolutos do pacote, não relativos.
6. Quando a chamada quebra, um parâmetro por linha e, onde a linguagem permitir, vírgula no último argumento.

## Fora do estilo (não copie, e por quê)

- Domínio em português no nome (`ClientePage` em `customer_page.dart`): tudo em inglês, e arquivo igual à classe.
- Campos em `snake_case` com `ignore_for_file` para calar o lint: use o padrão da linguagem e converta o nome só na leitura e escrita do banco.
- Silenciar lint em massa: corrija a causa.
- `print(e)` no `catch` e função que devolve nulo calado no erro: registre o erro e devolva um erro claro.
- Camada que só repassa a chamada para a de baixo: crie a camada quando houver regra.
- Contrato e implementação (`XRepository` / `XRepositoryImpl`) para toda classe: só quando há duas implementações ou o teste precisa trocar uma.
- Telas ou arquivos de mais de ~400 linhas: quebre em partes na pasta da funcionalidade.
- Pasta copiada para outra tela, com as mesmas classes duplicadas: reaproveite.
- Forçar valor que pode faltar (`!`), exceção sem mensagem, listener removido com uma função nova que não remove nada.
- Sem testes: código novo com regra tem teste.
- Mensagem de commit vaga ("backup", "atualização"): siga o padrão de commit do projeto.
