---
paths:
  - "spec/**"
  - "test/**"
  - "Makefile"
  - "ia-kit.mk"
  - ".ia-kit.conf"
---

# Testes (RSpec ou Minitest)

Implementar ou corrigir bug: skill `tdd-e-engenharia` (teste primeiro).
Pirâmide em 3 camadas: `AGENTS.md` §3. Configuração: `.ia-kit.conf`.

- Por item: só os specs que o item cria ou altera e os do arquivo mudado.
- Spec espelho: `app/models/user.rb` → `spec/models/user_spec.rb`.
  Minitest: ajuste `TEST_ROOT`, `TEST_GLOB` e `TEST_PADRAO` no `.ia-kit.conf`.
- FactoryBot em vez de fixtures grandes. `build` quando não precisa do banco.
- Request specs para a API; system specs só para fluxos críticos (são lentos).
- Sem chamadas HTTP reais: WebMock ou VCR.
- Pastas inteiras só na Camada 2. Suíte completa só a pedido do responsável.

> ⚠️ Nunca canalize a saída de testes. Grave em arquivo e leia depois.
