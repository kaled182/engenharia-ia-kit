---
paths:
  - "**/tests/**"
  - "**/test_*.py"
  - "conftest.py"
  - "pytest.ini"
  - "frontend/**/*.spec.*"
  - "Makefile"
  - "ia-kit.mk"
  - ".ia-kit.conf"
---

# Testes (pytest-django ou manage.py test + Vitest)

Implementar ou corrigir bug: skill `tdd-e-engenharia` (teste primeiro).
Pirâmide em 3 camadas: `AGENTS.md` §3. Configuração: `.ia-kit.conf`.

- Por item: só os testes que o item cria ou altera e os do módulo mudado.
- Teste espelho: `apps/<app>/x.py` → `apps/<app>/tests/test_x*.py`.
- pytest-django: `@pytest.mark.django_db` só nos testes que tocam o banco.
- Runner do Django (`manage.py test`) recebe rótulos com ponto, não caminhos. Ajuste
  `TEST_CMD` no `.ia-kit.conf` se não usar pytest.
- Fábricas (factory_boy) em vez de fixtures JSON grandes.
- Flags e settings nos testes: `override_settings` ou `settings` do pytest-django.
- Pastas inteiras só na Camada 2. Suíte completa só a pedido do responsável.

> ⚠️ Nunca canalize a saída de testes. Grave em arquivo e leia depois.
