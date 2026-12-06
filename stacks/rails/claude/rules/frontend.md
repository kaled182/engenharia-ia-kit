---
paths:
  - "app/javascript/**"
  - "app/views/**"
  - "app/components/**"
---

# Frontend (Rails)

Antes do commit: skill `design-ui-impecavel` (regra zero: os tokens do projeto mandam).

- Hotwire primeiro (Turbo + Stimulus). JavaScript próprio só quando o Hotwire não chega.
- Um controller Stimulus por comportamento, nome pelo que faz.
- Partials e ViewComponents para repetição. Sem lógica de negócio na view.
- Helpers para formatação; datas e moedas pela localização (`I18n`).
- Toda página nova responde "onde o usuário clica para chegar aqui?".
- Pouco texto na tela: só o que a pessoa precisa para agir agora.
- Acessibilidade: foco visível, rótulos em campos, contraste AA.
- Sem fontes ou ícones de CDN externo. Sirva-os do próprio projeto.
