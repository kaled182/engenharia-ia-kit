---
name: design-ui-impecavel
description: Criar, mudar ou revisar interface com acabamento profissional. Use ao criar ou alterar tela, página, componente, formulário, tabela, modal, CSS, Tailwind ou tema; ao revisar UI antes do commit; ou quando aparecem as palavras tela, página, componente, layout, visual, design, CSS, estilo, responsivo, acessibilidade, contraste, «tela amadora», «ficou feio», polir, revisar UI, auditoria de UI.
---

# Design de UI impecável

## Regra zero: o projeto manda

1. Procure as decisões do projeto **antes** de desenhar: `DESIGN.md`, config do Tailwind,
   variáveis CSS (`:root`), tokens, biblioteca de componentes, telas vizinhas.
2. Use só as cores, fontes, espaçamentos e raios desses tokens.
3. Reuse um componente existente antes de criar outro.
4. As proibições de `references/checklist.md` valem só onde o projeto não decidiu nada.
   Se o projeto decidiu, siga o projeto.

## Fundamentos

| Tema | Regra |
|---|---|
| Hierarquia | uma ação principal por tela; o olho chega primeiro ao que importa |
| Tipografia | escala fixa (ex.: 12/14/16/20/24/32); no máximo 2 famílias; peso para dar ênfase |
| Espaçamento | escala fixa (ex.: 4/8/12/16/24/32); o mesmo espaço entre itens do mesmo grupo |
| Contraste | WCAG AA: 4,5:1 no texto, 3:1 em texto grande e ícones de ação |
| Estados | vazio, carregando, erro, desabilitado e sucesso desenhados, não esquecidos |
| Responsivo | confira em 390, 768 e 1280 px; sem rolagem horizontal; alvo ≥ 44 px no celular |
| Foco | foco visível em todo controle; ordem do Tab segue a leitura |
| Movimento | respeite `prefers-reduced-motion`; transição ≤ 200 ms, só em propriedades nomeadas |
| Texto | pouco texto: só o que a pessoa precisa para agir agora; ajuda no «?» ou no `title` |

## Ao criar ou mudar uma tela

1. Leia os tokens e uma tela vizinha parecida.
2. Desenhe os estados antes do caminho feliz: vazio, carregando, erro.
3. Implemente com os componentes e tokens do projeto.
4. Rode a auditoria abaixo. Corrija os P0 e P1 antes do commit.

## Auditoria (rotina)

1. Abra a tela em 390, 768 e 1280 px. Tema claro e escuro, se o projeto tem os dois.
2. Percorra a tela só com o teclado.
3. Passe a lista de `references/checklist.md`, item a item.
4. Meça o contraste dos pares de cor duvidosos.
5. Force cada estado: lista vazia, erro do servidor, carregamento lento, botão desabilitado.
6. Escreva os achados com a severidade.

## Severidades da crítica

| Nível | Significado | Ação |
|---|---|---|
| **P0** | bloqueia o uso ou exclui alguém (sem foco, contraste ilegível, ação inalcançável) | corrija agora |
| **P1** | erro visível ou estado faltando (erro sem mensagem, quebra em 390 px) | corrija antes do commit |
| **P2** | padrão amador ou fora dos tokens (ver checklist) | corrija na mesma entrega, se couber |
| **P3** | polimento | registre como item na fila |

Formato de cada achado: `P1 · arquivo:linha · o que está errado · a correção`.

## Detector opcional

- Com `IMPECCABLE_DETECT="1"` no `.ia-kit.conf` (padrão `0`), rode também:
  `DO_NOT_TRACK=1 npx impeccable detect <pasta>`.
- O detector baixa um pacote da internet. Só rode com a opção ligada pelo responsável.
- O resultado do detector é sugestão. A regra zero continua a valer.

## Referências

- `references/checklist.md` — padrões amadores e a correção de cada um.
