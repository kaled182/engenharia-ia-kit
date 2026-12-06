---
name: arquivar-docs
description: Arquivar documentos de planejamento concluídos (specs, planos, desenhos, rascunhos). Use quando a pasta de docs está cheia de specs velhas, ao fechar uma rodada, ou quando aparecem as palavras arquivar, limpar docs, specs antigas, planos concluídos, organizar documentação.
---

# Arquivar documentos concluídos

> ⚠️ Nunca apague um documento. Mova-o com `git mv`. O histórico fica.

## 1. Critério

Um documento entra na lista só se cumpre **os três**:

1. **Idade:** mais de 30 dias sem alteração (`git log -1 --format=%cs -- <arquivo>`).
2. **Concluído:** todos os itens que ele cita estão fechados na fila.
3. **Sem referência viva:** nenhum arquivo fora de `docs/arquivo/` aponta para ele
   (`git grep -l "<nome-do-arquivo>" -- ':!docs/arquivo'`).

## 2. Mostrar a lista antes

1. Monte a tabela: arquivo, última alteração, itens citados, estado, referências.
2. Mostre a tabela ao responsável. Espere o "sim".
3. Na dúvida sobre um arquivo, deixe-o fora.

## 3. Mover

```bash
mkdir -p docs/arquivo/AAAA-MM
git mv docs/specs/<arquivo>.md docs/arquivo/AAAA-MM/
```

- `AAAA-MM` é o mês da última alteração do documento.
- Mova por lote, num commit só: `docs: arquiva N specs concluídas`.

## 4. Índice

1. Atualize `docs/arquivo/README.md`: uma linha por arquivo (data, título, itens).
2. Atualize os índices que citavam os arquivos movidos.
3. Confira que nenhum link quebrou: `git grep -n "<nome>"`.
