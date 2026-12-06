---
paths:
  - "backend/tests/**"
  - "frontend/src/**/__tests__/**"
  - "frontend/**/*.spec.ts"
  - "Makefile"
  - "ia-kit.mk"
  - ".ia-kit.conf"
---

# Testes (pytest + Vitest)

Implementar ou corrigir bug: skill `tdd-e-engenharia` (teste primeiro).
Pirâmide em 3 camadas: `AGENTS.md` §3. Configuração: `.ia-kit.conf`.

- Por item: só os testes que o item cria ou altera e os do módulo mudado.
- Teste espelho: `backend/app/<dominio>/x.py` → `backend/tests/<dominio>/test_x*.py`.
  Mantenha o espelho: é ele que a Camada 1 encontra.
- Pastas inteiras só na Camada 2. Suíte completa só a pedido do responsável.
- Testes de integração do banco usam um Postgres real, nunca mock.
- Cada teste limpa o que cria. Fixture que faz commit tem teardown.
- Flags e variáveis de ambiente nos testes: `monkeypatch`, nunca o ambiente global.
- Frontend: Vitest + Vue Test Utils. Stub de `RouterLink`, não mock do `vue-router`.

> ⚠️ Nunca canalize a saída de testes. Grave em arquivo e leia depois.
