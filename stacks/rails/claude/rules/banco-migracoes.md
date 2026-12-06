---
paths:
  - "db/migrate/**"
  - "db/schema.rb"
  - "db/structure.sql"
  - "app/models/**"
---

# Banco e migrações (Rails)

Antes do commit: skill `revisao-seguranca-db`.

- Uma migração, uma intenção. `db/schema.rb` atualizado no mesmo commit.
- Prefira `change` reversível. Sem reversão automática: `up` e `down` explícitos.
- Considere a gem `strong_migrations`: ela recusa operações perigosas em produção.
- Índice em tabela grande: `algorithm: :concurrently` com `disable_ddl_transaction!`.
- Coluna nova em tabela grande: sem default volátil; backfill separado, em lotes
  (`in_batches(of: 1000)`).
- Remover coluna: primeiro `ignored_columns` no modelo e deploy; depois a migração.
- Renomear coluna ou tabela: em duas fases, nunca `rename_column` direto em produção.
- Chave estrangeira com `add_foreign_key ..., validate: false` e validação depois.
- Migrações nunca em paralelo entre branches.
