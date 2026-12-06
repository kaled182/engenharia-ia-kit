---
name: tdd-e-engenharia
description: Implementar com testes primeiro e com a menor mudança que resolve. Use ao implementar uma funcionalidade, corrigir um bug, criar um arquivo novo no código da aplicação, escrever ou mudar testes, ou quando aparecem as palavras implementar, corrigir, bug, defeito, regressão, teste, TDD, refatorar, fatia, atalho, gambiarra.
---

# TDD e engenharia

Ligação com a pirâmide: cada passo fecha na Camada 1 (`make check-commit`); a entrega
fecha na Camada 2 (`make test-changed`); o deploy na Camada 3 (`AGENTS.md` §3).

## 1. Vermelho → verde → refatorar

1. **Vermelho:** escreva um teste que falha pelo motivo certo. Rode-o e veja falhar.
2. **Verde:** escreva o mínimo de código para o teste passar.
3. **Refatorar:** limpe com os testes verdes. Rode-os de novo.
4. Repita por comportamento. Um teste, um comportamento.

## 2. Bug: primeiro o teste que reproduz

1. Reproduza o bug num teste que falha. Sem reprodução, não há correção.
2. Procure **todos** os chamadores da função antes de mudar:
   `git grep -n "<nome_da_funcao>"`. O mesmo defeito pode estar noutro lugar.
3. Corrija a causa, não o sintoma. Veja o teste passar.
4. Deixe o teste no projeto: ele guarda contra a regressão.

## 3. Fatias verticais

- Cada fatia atravessa as camadas de ponta a ponta (banco → serviço → API → tela).
- Cada fatia é pequena, testável e entregável sozinha.
- Nunca «todo o banco primeiro, toda a tela depois».

## 4. Escada da menor mudança

Suba um degrau só quando o anterior não resolve:

1. **Já existe?** A funcionalidade já está no produto? Dê acesso; não construa.
2. **Já está no código?** Há função, componente ou utilitário que faz isto? Reuse.
3. **A linguagem ou a plataforma faz?** Biblioteca padrão, recurso do framework, do banco.
4. **Uma dependência instalada faz?** Use-a. Dependência nova pede justificação.
5. **Resolve numa linha?** Faça a linha.
6. **Código mínimo:** só então escreva código novo, o menor que passa no teste.

## 5. Atalhos

- Atalho consciente leva o comentário: `shortcut: <limite>, <quando melhorar>`.
  Exemplo: `# shortcut: até 1 000 linhas, paginar quando passar disso`.
- **Nunca** corte nestes pontos: validação na fronteira de confiança, tratamento de perda
  de dados, segurança, acessibilidade.

## 6. Erros explícitos

- Sem `except` vazio, sem `catch {}` mudo, sem `rescue nil`.
- Capture o erro específico. Registre-o no log com contexto. Propague ou responda.
- Um fallback silencioso esconde defeitos. Se houver fallback, registre que ele agiu.

## 7. Autorrevisão antes de fechar a branch

Leia o diff inteiro em dois eixos:

| Eixo | Pergunta |
|---|---|
| **Especificação** | o diff faz o que o item pede, e só isso? cada critério tem um teste? |
| **Padrões** | segue as rules do projeto, nomes, camadas, tratamento de erro, tokens de UI? |

- Corrija o que achar. Depois rode `make test-changed` com a saída em arquivo.
- Mudou UI? Skill `design-ui-impecavel`. Mudou banco ou autenticação? Skill
  `revisao-seguranca-db`.

## Referências

- `references/exemplos.md` — exemplos curtos de cada regra.
