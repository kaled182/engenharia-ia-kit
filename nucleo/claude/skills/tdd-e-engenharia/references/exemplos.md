# Exemplos curtos

## Bug com teste que reproduz

Relato: «o total do pedido ignora o desconto quando há frete grátis».

1. Teste que falha:

   ```python
   def test_total_aplica_desconto_com_frete_gratis():
       pedido = novo_pedido(itens=[100], desconto=10, frete_gratis=True)
       assert pedido.total() == 90
   ```

2. `git grep -n "def total"` e `git grep -n "frete_gratis"`: o mesmo cálculo existe no
   relatório de vendas. Corrija os dois, ou extraia uma função única.
3. Teste verde. Commit com o código do item.

## Fatia vertical

Item: «exportar clientes em CSV».

| Fatia | Atravessa | Teste |
|---|---|---|
| 1 | consulta → rota → botão, só com nome e e-mail | rota devolve CSV com 2 colunas |
| 2 | filtros da tela atual aplicados ao CSV | CSV respeita o filtro |
| 3 | permissão e auditoria da exportação | sem permissão: 403; com: linha na auditoria |

Errado: «fatia 1 = toda a consulta; fatia 2 = toda a rota; fatia 3 = a tela».

## Escada da menor mudança

Pedido: «formatar datas no padrão local».

1. Já existe? A tela vizinha mostra datas: qual função usa?
2. Achou `formatarData()` em `utils/`. Reuse. Fim.
3. Se não houvesse: `Intl.DateTimeFormat` (plataforma) resolve. Não instale biblioteca.

## Atalho marcado

```python
# shortcut: busca em memória até ~5 000 itens, mover para o banco quando passar disso
itens = [i for i in todos if termo in i.nome.lower()]
```

## Erro explícito

Errado:

```python
try:
    enviar(email)
except Exception:
    pass
```

Certo:

```python
try:
    enviar(email)
except TimeoutError:
    logger.warning("envio_email_timeout", destino_id=destino.id)
    raise
```
