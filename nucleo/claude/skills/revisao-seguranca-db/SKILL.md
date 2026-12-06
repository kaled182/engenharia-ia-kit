---
name: revisao-seguranca-db
description: Revisar a segurança de uma mudança no banco de dados. Use ao escrever ou revisar migração, SQL cru, política RLS, índice, constraint, backfill, alteração de tabela grande, ou qualquer código que leia ou grave dados pessoais. Palavras: migração, migration, SQL, RLS, índice, lock, backfill, rollback, PII, LGPD, dados pessoais.
---

# Revisão de segurança do banco

Rode esta lista antes do commit. Cada "não" vira correção ou item na fila.

## Migração

- [ ] Uma migração, uma intenção. Sem mudanças acumuladas de geração automática.
- [ ] A migração tem `downgrade`/rollback, ou o motivo de não ter está escrito nela.
- [ ] Coluna nova em tabela grande: nula ou com default constante (sem reescrita da tabela).
- [ ] Renomear ou remover coluna: em duas fases (expandir → migrar o código → contrair).
- [ ] Índice em tabela grande: criado de forma concorrente, fora de transação.
- [ ] Sem `ALTER` que segura lock exclusivo por muito tempo. Use `lock_timeout` curto.
- [ ] Constraints e índices com nome explícito.
- [ ] Migração nunca em paralelo com outra; o deploy aplica uma de cada vez.

## Backfill

- [ ] Em lotes (ex.: 1 000 linhas), com commit por lote e pausa entre lotes.
- [ ] Idempotente: rodar duas vezes dá o mesmo resultado.
- [ ] Mede antes (quantas linhas) e depois (quantas mudaram).
- [ ] Fora da migração de esquema quando é longo.

## Isolamento e acesso

- [ ] Tabela multiempresa: filtro por empresa/tenant e política RLS, se o projeto usa.
- [ ] Chave estrangeira composta quando as duas tabelas têm o tenant.
- [ ] Endpoint público em tabela com RLS usa função com privilégio controlado.
- [ ] Teste prova que o banco recusa a escrita cruzada entre tenants.

## Consultas

- [ ] Sem SQL montado por concatenação de texto do usuário. Use parâmetros.
- [ ] Consulta nova em tabela grande tem índice que a sirva (confira com `EXPLAIN`).
- [ ] Sem N+1 em listagens.

## Dados pessoais

> ⚠️ Operação sobre dados pessoais em produção pede autorização específica do
> responsável e auditoria planejado → concluído/falhou (`AGENTS.md` §6).

- [ ] Dado pessoal sensível cifrado em repouso.
- [ ] Log e auditoria não imprimem dado pessoal.
- [ ] Teste usa dados fictícios.

## Saída

Liste os achados: arquivo, linha, risco (alto, médio, baixo), correção proposta.
