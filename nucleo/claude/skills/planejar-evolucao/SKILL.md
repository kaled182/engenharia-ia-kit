---
name: planejar-evolucao
description: Planejar um item novo antes de escrever código. Use ao pegar um item da fila, ao começar uma evolução, funcionalidade ou correção com mais de 3 passos, ao escrever uma spec ou um plano, ou quando aparecem as palavras planejar, plano, desenho, spec, evolução, item novo, feature, nova tela, novo endpoint.
---

# Planejar uma evolução

Regras do fluxo: `AGENTS.md` §2 a §4. Implementação: skill `tdd-e-engenharia`.

## 1. Já existe? (escada)

Suba um degrau só quando o anterior responde «não»:

1. **No produto:** a funcionalidade já existe? Procure no menu, nas rotas, nas permissões.
   Se existe, garanta o acesso (permissão, menu, aviso). Não construa.
2. **No código:** há função, componente ou módulo que faz parte disto? Estenda.
   Nunca uma segunda versão ao lado.
3. **Na plataforma:** a linguagem, o framework ou o banco já resolve?
4. **Numa dependência instalada:** alguma já faz isto?
5. Só então: código novo.

Registre a procura no item antes de desenhar: o que existe, onde, quem acessa.

## 2. Perguntas antes do desenho

Faça as perguntas **uma de cada vez**, até não restar dúvida que mude o desenho:

- Quem usa? Onde clica para chegar? O que faz hoje sem isto?
- Qual é o critério de pronto, em frases testáveis?
- O que fica fora do âmbito?
- Que dado entra, de onde, e quem pode ver?
- O que acontece no erro, no vazio e no volume grande?

Responda você mesmo o que o código responde. Pergunte ao responsável só o que é decisão.

## 3. Desenho curto (só se for algo novo)

- O problema numa frase. O contrato: tabelas, rotas, assinaturas, nomes.
- Opções com custo e risco, numa tabela. A escolha e o porquê.

## 4. Plano em fatias verticais

A unidade do plano é a **fatia vertical**: atravessa banco → serviço → API → tela, é pequena
e entregável sozinha. Para cada fatia:

| Campo | Conteúdo |
|---|---|
| Arquivos | a lista exata que a fatia cria ou altera |
| Teste | o arquivo de teste e o caso que prova a fatia, **definido aqui, antes do código** |
| Camada | 1 na fatia; 2 no fechamento |
| Paralelo? | sim só se não toca arquivos de outra fatia |

- Migração nunca em paralelo com outra migração.
- Mais de um dia de trabalho? Parta em itens filhos na fila.

## 5. Branch curta

```bash
git switch {{BRANCH_INTEGRACAO}} && git pull --ff-only
git switch -c feat/ev-XXXX-<tema>      # ou fix/ev-XXXX-<tema>
```

## 6. Executar pelas camadas

1. Em cada fatia: teste primeiro (skill `tdd-e-engenharia`), depois `make check-commit`.
2. No fechamento: `make test-changed > /tmp/camada2.log 2>&1; echo "rc=$?"`.
3. Merge na integração sem squash. Apague a branch curta.
4. A Camada 3 fica para o deploy (skill `portao-deploy`).
