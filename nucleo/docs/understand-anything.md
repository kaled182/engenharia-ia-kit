# Understand-Anything: grafo do código para entender o projeto

## O que é

[Understand-Anything](https://github.com/KnowifyLab/Understand-Anything) (MIT) é um plugin do
Claude Code. Ele lê o projeto com vários agentes e monta um grafo de arquivos, funções,
classes e dependências. Depois você explora o grafo num painel web ou faz perguntas sobre ele.

O kit **não copia** o plugin. A instalação opcional baixa o original no escopo do projeto,
fixado no commit `b861852dda79273bd9d2e01c3160d42e2df510d2` (release 2.9.8).

## Quando usar

| Use para | Não use para |
|---|---|
| Entrar num projeto desconhecido (`/understand-onboard`) | Achar quem chama uma função antes de editar: um grafo estrutural (tree-sitter) é mais barato e não gasta tokens |
| Explicar um fluxo de negócio (`/understand-domain`, `/understand-chat`) | Revisão de PR: siga `make revisao-ia` |
| Ver o impacto das mudanças locais (`/understand-diff`) | Uma busca simples: `grep` resolve |

## Preparar uma vez por projeto

1. Instale o Node.js 22 ou mais novo e o pnpm 10 ou mais novo. O `/understand` compila o
   núcleo do plugin na primeira vez (`pnpm install`, que baixa pacotes do npm).
2. Rode `make instalar-plugin-understand`. Alternativamente:
   ```bash
   ./engenharia-ia-kit/instalar.sh ~/projetos/meu-app --stack fastapi-vue --com-plugin-understand
   ```
   Uma configuração existente com outra origem não é trocada em silêncio.
3. Dentro do Claude Code, rode `/reload-plugins`.

O kit põe `.ua/` e `.understand-anything/` no `.gitignore`. O grafo é local, grande e
pode ser gerado de novo.

## Uso

```text
/understand                  # primeira análise: lê o projeto inteiro
/understand backend/app/x    # só uma pasta (projetos grandes)
/understand-dashboard        # painel web com o grafo
/understand-chat <pergunta>  # pergunta sobre o código
/understand-diff             # impacto das mudanças locais
/understand-explain <arquivo>
/understand-onboard          # guia para quem chega ao projeto
/understand-domain           # domínios, fluxos e passos de negócio
```

Se o Claude mostrar os comandos com prefixo (`/understand-anything:understand`), use o prefixo.

## Custos e limites

- **Medido (15/12, projeto FastAPI):** uma pasta de 21 arquivos e 6,3 mil linhas levou cerca de 15 min e custou
  US$ 11,37. Uma pergunta ao `/understand-chat` custou US$ 0,80. Ao analisar uma pasta, o grafo fica em
  `<pasta>/.ua/`.
- **Python:** a 2.9.8 não resolve imports absolutos (`from app.x import y`). As ligações entre módulos ficam
  incompletas. Para «quem chama o quê», use `grep`.

- **A primeira análise gasta muitos tokens** em projeto grande. Comece por uma pasta. As
  análises seguintes só leem os arquivos alterados.
- O código vai para o mesmo provedor de modelo que o Claude Code já usa. Nada sai para outro
  serviço, salvo: `pnpm install` (npm), o painel (pode baixar o visualizador da release no
  GitHub) e `/understand-figma` (API do Figma, só se você usar).
- **Deixe o `autoUpdate` desligado** (o padrão). Ligado, os hooks do plugin mandam o Claude
  atualizar o grafo a cada commit e no início da sessão, sem pedir confirmação. Isso gasta
  tokens sem você ver.
- A 2.10 trouxe o «Understand Anything Cloud», que envia o grafo para fora. Essa versão não
  está fixada no kit. Não use esse recurso com código privado sem aprovação do responsável.
- O grafo é uma explicação feita por modelo. Ele pode errar. Confirme no código antes de
  decidir.

## Atualizar a versão fixada

1. Escolha uma release com **pelo menos duas semanas**.
2. Leia `understand-anything-plugin/hooks/` e os scripts das skills nesse commit (rede,
   escrita fora do projeto, hooks novos).
3. Troque `ref` e `versao` em `scripts/ia-kit/dupla_ia.py` (`PLUGINS["understand"]`), este
   guia, o `NOTICE.md` e os testes, no mesmo commit.

## Desinstalar

`/plugin` → Installed → understand-anything → Uninstall, e apague `.ua/`. A desinstalação do
kit não remove o plugin, do mesmo jeito que acontece com o plugin do Codex.
