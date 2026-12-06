---
name: revisao-seguranca-db
description: Revisar a segurança de uma mudança no banco de dados. Use ao escrever ou revisar migração, SQL cru, política RLS, índice, constraint, backfill, alteração de tabela grande, ao mudar autenticação, permissão ou endpoint de API, ou qualquer código que leia ou grave dados pessoais. Palavras: migração, migration, SQL, RLS, índice, lock, backfill, rollback, PII, LGPD, dados pessoais, autenticação, permissão, endpoint, IDOR.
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

## Autenticação e API

- [ ] Toda rota nova exige autenticação, salvo decisão escrita de ser pública.
- [ ] Busca por id filtra pelo dono ou pelo tenant (sem IDOR).
- [ ] Permissão checada no servidor, não só escondida na tela.
- [ ] Entrada validada por schema na fronteira; erro sem detalhe interno.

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

## Achados: prova, verificação e severidade

1. **Rastro completo:** cada achado cita a fonte (entrada), cada passo (arquivo:linha) e o
   sumidouro (query, migração, log). Sem rastro, é hipótese.
2. **Vulnerabilidade ou reforço:** vulnerabilidade tem caminho explorável demonstrado.
   Falta de defesa em profundidade sem caminho explorável é **reforço**.
3. **Quem verifica não é quem achou:** peça a um agente separado para refutar cada
   vulnerabilidade, só com o rastro.
4. **Severidade = probabilidade × impacto** (alta, média, baixa em cada eixo).

## Saída

| Tipo | Arquivo:linha | Rastro | Probabilidade × impacto | Correção |
|---|---|---|---|---|

Vulnerabilidade confirmada vira correção agora ou item na fila. Reforço vira item.
