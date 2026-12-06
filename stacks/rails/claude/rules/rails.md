---
paths:
  - "app/**/*.rb"
  - "lib/**/*.rb"
  - "config/**/*.rb"
---

# Rails

Rota, autenticação ou permissão: skill `revisao-seguranca-db`. Código novo: skill `tdd-e-engenharia`.

- Controllers finos: recebem, autorizam, chamam e respondem.
- Regra de negócio em modelos ou em objetos de serviço (`app/services`).
- Strong parameters em toda ação que grava.
- Autorização explícita em toda ação (Pundit, CanCanCan ou equivalente).
- `includes`/`preload` nas listagens (sem N+1). Ative o Bullet em desenvolvimento.
- Escrita em várias tabelas: `ActiveRecord::Base.transaction`.
- Sem SQL com interpolação de texto do usuário. Use `where(campo: valor)` ou `?`.
- Jobs (`ActiveJob`) idempotentes: rodar duas vezes dá o mesmo resultado.
- Segredos em `credentials` ou variáveis de ambiente. Nunca no repositório.
- RuboCop limpo nos arquivos tocados (Camada 1).
- Logs sem dado pessoal. Use `filter_parameters`.
