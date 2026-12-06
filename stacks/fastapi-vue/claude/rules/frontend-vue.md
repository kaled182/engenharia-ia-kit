---
paths:
  - "frontend/**"
---

# Frontend Vue 3

Antes do commit: skill `design-ui-impecavel` (regra zero: os tokens do projeto mandam).

- Só Composition API com `<script setup>`. Com TypeScript: `<script setup lang="ts">`.
- Componentes em PascalCase; composables `useXxx`; stores Pinia `useXxxStore`.
- `defineProps<{ ... }>()` e `defineEmits<{ ... }>()` tipados.
- Procure um componente existente antes de criar outro.
- Dados do servidor por uma camada única (ex.: TanStack Query ou um cliente Axios central).
- Toda página nova responde "onde o usuário clica para chegar aqui?" e tem permissão.
- Pouco texto na tela: só o que a pessoa precisa para agir agora.
- Acessibilidade: foco visível, rótulos em campos, contraste AA.
- Sem fontes ou ícones de CDN externo. Sirva-os do próprio projeto.
- Tabela larga vira cartões no celular.
- Verificação de tipos (`vue-tsc`) roda na Camada 2, só se houver `tsconfig.json`.
