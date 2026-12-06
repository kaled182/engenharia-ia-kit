---
paths:
  - "backend/alembic/**"
  - "backend/**/models.py"
  - "backend/**/models/**"
---

# Banco e migrações (Alembic)

Antes do commit: skill `revisao-seguranca-db`.

- Uma migração, uma intenção. Revise o autogenerate: ele erra tipos, defaults e índices.
- Revise a migração sempre que mudar um modelo.
- Toda migração tem `downgrade`. Se não pode ter, escreva o porquê nela.
- Migrações nunca em paralelo entre branches ou agentes.
- Dê `name=` a `UniqueConstraint`, `Index` e `CheckConstraint`.
- PK UUID gerada pelo banco; `created_at`/`updated_at` com fuso.
- Tabela multiempresa: coluna de tenant `NOT NULL`, índice composto começando por ela,
  FK composta quando as duas tabelas têm o tenant.
- Índice em tabela grande: `postgresql_concurrently=True` dentro de
  `with op.get_context().autocommit_block():`.
- Backfill longo fica fora da migração de esquema, em lotes.
- Modelo novo: importe-o no `__init__` do pacote de modelos. Sem isso o Alembic não o vê.
