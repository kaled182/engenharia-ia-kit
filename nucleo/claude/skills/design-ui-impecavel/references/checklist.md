# Checklist de UI: padrões amadores

> Regra zero: estas proibições valem só onde o projeto não decidiu nada. Se o `DESIGN.md`,
> os tokens ou a biblioteca de componentes do projeto decidem outra coisa, siga o projeto.

Cada linha tem o padrão, porque é um problema e a correção. A severidade sugerida vem entre
parênteses.

## Estrutura

| Padrão | Problema | Correção |
|---|---|---|
| Cartão dentro de cartão (P2) | duas bordas e dois fundos competem; a hierarquia some | um só nível de cartão; agrupe por espaço ou por um divisor |
| Rolagem dentro de rolagem (P1) | a roda do mouse prende; no celular a página trava | uma só área rolável por eixo; limite a altura só em listas longas |
| Ícone num quadrado acima de cada título (P2) | decoração repetida; nada se destaca | ícone só quando ajuda a reconhecer; nunca em todos os blocos |
| Muitas ações primárias (P1) | a pessoa não sabe o que fazer | uma ação primária; as outras secundárias ou num menu |
| Tabela larga no celular (P1) | rolagem horizontal; colunas cortadas | cartões abaixo de 768 px |

## Cor

| Padrão | Problema | Correção |
|---|---|---|
| Texto cinza sobre fundo colorido (P0/P1) | contraste baixo; ilegível ao sol | texto com a cor de contraste do token; meça 4,5:1 |
| Gradiente genérico roxo-azul (P2) | marca de tela gerada sem critério | cores da marca; fundo liso quando em dúvida |
| Cor fora dos tokens (P2) | a tela diverge do resto do produto | use o token mais próximo; peça um token novo se falta |
| Cor como único sinal (P1) | quem não distingue cores perde a informação | some texto ou ícone ao lado da cor |
| Tom inexistente da paleta (P2) | a classe não gera CSS e falha em silêncio | confira a config antes de usar um tom |

## Tipografia e texto

| Padrão | Problema | Correção |
|---|---|---|
| Fonte fora dos tokens (P2) | três ou mais famílias; aspecto de colagem | as famílias do projeto; no máximo 2 |
| Tamanhos soltos (13, 15, 17 px) (P2) | ritmo quebrado | a escala tipográfica do projeto |
| Parágrafo que explica a tela (P2) | ninguém lê; empurra o conteúdo para baixo | apague; ponha a ajuda no «?» ou no `title` |
| Subtítulo que repete o título (P3) | ruído | apague |
| Emoji como ícone (P2) | renderiza diferente em cada sistema; sem rótulo acessível | ícones da biblioteca do projeto, com `aria-label` quando sozinhos |

## Dados

| Padrão | Problema | Correção |
|---|---|---|
| Métrica inventada (P0) | número falso num painel engana quem decide | só dados reais; sem dado, estado vazio |
| Número sem unidade nem formato local (P2) | «1234.5» não diz nada | `Intl.NumberFormat`, unidade explícita |
| Data em formato estrangeiro (P2) | confunde dia e mês | formato local (`Intl.DateTimeFormat`) |

## Interação e acessibilidade

| Padrão | Problema | Correção |
|---|---|---|
| Alvo de toque < 44 px no celular (P1) | toque errado; frustração | mínimo 44 × 44 px; aumente a área, não o ícone |
| Foco invisível (`outline: none` sem troca) (P0) | quem usa teclado se perde | anel de foco do token, sempre visível |
| `transition: all` (P2) | anima propriedades erradas; custa desempenho | nomeie as propriedades (`opacity`, `transform`) |
| Movimento sem `prefers-reduced-motion` (P1) | enjoo em quem pediu menos movimento | desligue ou reduza a animação nessa preferência |
| Campo sem rótulo (só placeholder) (P1) | o rótulo some ao digitar; leitor de tela não lê | `<label>` ligado ao campo |
| Botão desabilitado sem motivo (P2) | a pessoa não sabe o que falta | diga o motivo perto do botão ou no `title` |
| Erro só no console (P1) | a pessoa acha que funcionou | mensagem na tela, perto da ação, com o próximo passo |

## Estados

- [ ] Vazio: diz o que falta e oferece a ação para começar.
- [ ] Carregando: esqueleto ou indicador; o layout não pula quando os dados chegam.
- [ ] Erro: mensagem clara, ação de tentar de novo.
- [ ] Desabilitado: aparência distinta e motivo.
- [ ] Sucesso: confirmação curta (toast ou mudança visível).

## Fecho

- [ ] 390, 768 e 1280 px sem rolagem horizontal.
- [ ] Tema escuro (se existe) sem texto ilegível.
- [ ] Navegação completa só com o teclado.
- [ ] Nenhuma cor, fonte ou espaçamento fora dos tokens.
