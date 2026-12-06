---
paths:
  - "Makefile"
  - "ia-kit.mk"
  - ".ia-kit.conf"
  - "{{PASTA_DE_TESTES}}/**"
---

# Testes

Implementar ou corrigir bug: skill `tdd-e-engenharia` (teste primeiro).
Pirâmide em 3 camadas: `AGENTS.md` §3. Configuração: `.ia-kit.conf`.

> Preencha `.ia-kit.conf` com os comandos da sua stack: `LINT_CMD`, `TEST_CMD`,
> `APP_ROOT`, `TEST_ROOT`, `TEST_PADRAO`. Vazio = passo pulado com aviso.
> Troque `{{PASTA_DE_TESTES}}` acima pela pasta dos testes.

- Por item: só os testes que o item cria ou altera e os do módulo mudado.
- Mantenha um teste espelho por módulo: é ele que a Camada 1 encontra.
- Pastas inteiras só na Camada 2. Suíte completa só a pedido do responsável.
- Cada teste limpa o que cria. Sem dependência de ordem entre testes.
- Sem chamadas de rede reais nos testes.
- Dados fictícios. Nunca dados de clientes.

> ⚠️ Nunca canalize a saída de testes. Grave em arquivo e leia depois.
