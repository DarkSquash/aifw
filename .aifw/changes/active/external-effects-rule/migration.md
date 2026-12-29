# Migração

Projetos existentes não precisam mudar nada: o `permissions.yaml` antigo continua válido.

- Quem quer confirmar escrita externa e publicação usa `externalServices.writes: human-approval`; `denied` nega as duas.
- Quem quer negar o deploy de produção grava `productionDeployment: denied`.
- `docs/migrations.md` ganha a nota sobre a mudança da Constitution §9.
