---
paths:
  - "backend/**/*.py"
---

# Backend Python (FastAPI)

Rota, autenticação ou permissão: skill `revisao-seguranca-db`. Código novo: skill `tdd-e-engenharia`.

## Camadas

- `router` chama `service`; `service` chama `repository`. Nunca o contrário.
- Só o `repository` toca na sessão do banco.
- Um módulo não importa o `repository` de outro. Use a API pública ou um evento.

## FastAPI e Pydantic

- Toda função de I/O é `async def`. Misturar sync e async pede justificação no código.
- Schemas por verbo: `XxxCreate`, `XxxUpdate`, `XxxResponse`.
- Nunca devolva um objeto do ORM. Passe por `XxxResponse.model_validate(obj)`.
- Dependências (`Depends`) para sessão, usuário e permissão. Sem estado global.
- Erros de domínio viram `HTTPException` no router, não no service.

## SQLAlchemy 2.0

- Use `select()` e `AsyncSession`. O `Query` legado é proibido.
- Carregue relações com `selectinload`/`joinedload` nas listagens (sem N+1).

## Estilo

- Ruff (lint e formato). Type hints em toda assinatura pública.
- Funções com alvo < 30 linhas. Acima de 50, extraia.
- Logs estruturados. Nunca `print`. Nunca dado pessoal no log.
- Imports absolutos a partir do pacote raiz.
- Endpoint novo: rota em kebab-case no plural; ação não-CRUD como sub-recurso
  (`POST /pedidos/{id}/aprovar`).
