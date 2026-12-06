---
paths:
  - "**/migrations/**"
  - "**/models.py"
  - "**/models/**"
---

# Banco e migrações (Django)

Antes do commit: skill `revisao-seguranca-db`.

- Mudou um modelo? Gere a migração no mesmo commit.
- A Camada 2 pode conferir: `python manage.py makemigrations --check --dry-run`
  (ponha-o em `CAMADA2_EXTRA_CMD` no `.ia-kit.conf`).
- Uma migração, uma intenção. Revise o arquivo gerado antes do commit.
- Migração de dados (`RunPython`) tem função reversa ou `RunPython.noop` com o porquê.
- Índice em tabela grande no Postgres: `AddIndexConcurrently` com `atomic = False`.
- Renomear ou remover campo: em duas fases (expandir → migrar o código → contrair).
- Constraints com `name=` explícito.
- Migrações nunca em paralelo entre branches. Conflito de número? Use `makemigrations --merge`
  e revise.
