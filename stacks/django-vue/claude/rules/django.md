---
paths:
  - "**/*.py"
---

# Django e DRF

Rota, autenticação ou permissão: skill `revisao-seguranca-db`. Código novo: skill `tdd-e-engenharia`.

## Apps

- Uma app por domínio. `models.py`, `views.py`, `serializers.py`, `urls.py`, `services.py`.
- Regra de negócio vive em `services.py` (ou no modelo), não na view nem no serializer.
- Uma app não mexe nas tabelas de outra por SQL. Use a API pública da outra app.

## ORM

- `select_related` para FK e `prefetch_related` para M2M nas listagens (sem N+1).
- Escrita que toca várias tabelas: `transaction.atomic()`.
- Sem `.raw()` com texto do usuário concatenado. Use parâmetros.
- `bulk_create`/`bulk_update` em lotes para volume.

## Views e DRF

- `ViewSet` + `Router` para CRUD. Ação extra com `@action`.
- `permission_classes` explícitas em toda view. Nunca `AllowAny` sem motivo escrito.
- Serializers por uso (lista, detalhe, escrita) quando os campos divergem.
- Paginação em toda listagem.

## Settings

- Settings partidos: `base.py`, `dev.py`, `prod.py`, `test.py`.
- Segredos só por variável de ambiente. Nunca no repositório.
- `DEBUG = False` em produção; `ALLOWED_HOSTS` explícito.

## Estilo

- Ruff (lint e formato). Type hints nas funções públicas. Logs estruturados, sem `print`.
