---
name: auditoria-seguranca-mensal
description: Auditoria de segurança do código, guiada por cobertura e com verificação independente. Use no início de cada mês, antes de um release grande, depois de mudar autenticação ou infraestrutura, ou quando aparecem as palavras auditoria de segurança, auditoria mensal, pentest do código, revisão de segurança, vulnerabilidade, OWASP, varredura de segurança, segredos vazados.
---

# Auditoria de segurança mensal

> ⚠️ **Nunca explore a produção.** Leia código, rode scanners locais e testes em base de
> teste. **Nunca imprima segredos nem dados pessoais** em relatório, log ou terminal:
> cite arquivo, linha e o nome do padrão.

## 0. Preparar

1. Rode `make auditoria-seguranca` (scanners disponíveis; `DRY=1` mostra o plano).
2. Abra `docs/auditorias/AAAA-MM-seguranca.md`. Preencha as seções vazias nesta ordem.
3. Leia a auditoria do mês anterior. Confira se os achados abertos foram corrigidos.

## 1. Reconhecimento

Monte o mapa antes de caçar:

- **Pontos de entrada:** rotas HTTP, webhooks, filas, tarefas agendadas, CLI, uploads.
- **Fronteiras de confiança:** onde um dado externo entra; onde muda o privilégio.
- **Fluxos de dados:** de cada entrada até banco, arquivo, comando, HTML, outro serviço, LLM.
- **Ativos:** segredos, dados pessoais, dinheiro, permissões de admin.

## 2. Caça guiada por cobertura

Percorra **todas** as classes de `references/classes-de-ataque.md`. Para cada classe,
anote no relatório: «verificada, sem achado», «achado N» ou «não se aplica (porquê)».
Uma classe sem anotação é uma lacuna da auditoria.

## 3. O que conta como achado

Um achado só conta com as duas provas:

1. **Rastro completo fonte → sumidouro:** a entrada controlada pelo atacante, cada função
   no caminho (arquivo:linha) e o ponto perigoso (query, comando, HTML, caminho, URL).
2. **Falha de fronteira demonstrada:** mostre que nenhuma validação, permissão ou escape no
   caminho impede o abuso. Um teste local que reproduz é a melhor prova.

- Sem as duas provas, é hipótese: registre em «Hipóteses não confirmadas».
- Falta de defesa em profundidade, sem caminho explorável, é **reforço**, não vulnerabilidade.

## 4. Verificação independente

> ⚠️ Quem verifica **nunca** é quem achou.

1. Para cada achado, despache um agente separado, sem o contexto da caça.
2. Entregue só o rastro e a afirmação. Peça para refutar.
3. Confirmado: o achado fica. Refutado: vai para «Descartados», com o motivo.

## 5. Severidade

Severidade = **probabilidade × impacto**.

| | Impacto baixo | médio | alto |
|---|---|---|---|
| **Probabilidade alta** | média | alta | crítica |
| **média** | baixa | média | alta |
| **baixa** | baixa | baixa | média |

- Probabilidade: quem alcança a entrada (anônimo > autenticado > admin) e quão fácil é.
- Impacto: o que se perde (dados de todos > de um tenant > de um usuário; escrita > leitura).

## 6. Repetir e fechar

1. Faça uma segunda passada nas classes com mais código tocado no mês.
2. Cada achado confirmado vira item na fila, com severidade e o rastro.
3. Os críticos e altos vão ao responsável no mesmo dia.
4. Feche o relatório com os números: classes cobertas, achados, reforços, descartados.

## Referências

- `references/classes-de-ataque.md` — as classes e o que procurar em cada uma.
- `references/relatorio.md` — o modelo do relatório mensal.
