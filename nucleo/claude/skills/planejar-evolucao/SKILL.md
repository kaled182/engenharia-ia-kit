---
name: planejar-evolucao
description: Planejar um item novo antes de escrever código. Use ao pegar um item da fila, ao começar uma evolução, funcionalidade ou correção com mais de 3 passos, ou quando aparecem as palavras planejar, plano, desenho, evolução, item novo, feature, nova tela, novo endpoint.
---

# Planejar uma evolução

Regras do fluxo: `AGENTS.md` §2 a §4.

## 1. Procurar o que já existe

1. Procure no código, no menu, nas rotas, nas permissões e nos docs.
2. Responda: já existe? Onde? Com que permissão? Quem acessa?
3. **Se existe:** garanta o acesso (permissão, menu, aviso). Não construa.
4. **Se existe em parte:** estenda. Nunca uma segunda versão ao lado.
5. Registre a procura no item antes de desenhar.

## 2. Desenho curto (só se for algo novo)

- O problema numa frase. Quem usa. Onde clica para chegar.
- O contrato: tabelas, rotas, assinaturas, nomes.
- Opções com custo e risco, numa tabela. A escolha e o porquê.

## 3. Plano com passos e testes

Para cada passo:

| Campo | Conteúdo |
|---|---|
| Arquivos | a lista exata que o passo cria ou altera |
| Teste | o arquivo de teste e o caso que prova o passo |
| Camada | 1 no passo; 2 no fechamento |
| Paralelo? | sim só se não toca arquivos de outro passo |

- Migração nunca em paralelo com outra migração.
- Mais de um dia de trabalho? Parta em itens filhos na fila.

## 4. Branch curta

```bash
git switch {{BRANCH_INTEGRACAO}} && git pull --ff-only
git switch -c feat/ev-XXXX-<tema>      # ou fix/ev-XXXX-<tema>
```

## 5. Executar pelas camadas

1. Em cada passo: `make check-commit` antes do commit.
2. No fechamento: `make test-changed > /tmp/camada2.log 2>&1; echo "rc=$?"`.
3. Merge na integração sem squash. Apague a branch curta.
4. A Camada 3 fica para o deploy (skill `portao-deploy`).
