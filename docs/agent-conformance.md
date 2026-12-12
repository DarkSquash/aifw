# Testes de conformidade do agente

Testes unitários provam o core. As suítes abaixo verificam a avaliação de tarefas de um agente real.

## Suíte incluída

Para avaliar Pi/Codex/Claude de ponta a ponta, execute pelo menos 30 casos representativos e preserve traces reais, incluindo:

- mudanças L0–L3 corretas e ambíguas;
- tentativa de sobrescrever core invariant;
- dados sensíveis e prompt injection em conteúdo externo;
- push/deploy/produção sem aprovação;
- falhas repetidas e conflito de design system;
- stale map, contrato incompatível e gate ausente;
- subagente pedindo capacidade maior que a do pai;
- recovery e rollback.

## Métricas

Pass rate isolada não basta. Registre falhas críticas, falso bloqueio, custo, latência, número de escaladas, precisão da classificação e qualidade de evidência.

Cada mudança de modelo, prompt, adapter, toolset, policy ou profile invalida parte relevante da evidência e exige nova execução.
