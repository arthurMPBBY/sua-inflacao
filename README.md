# Sua inflação

O IPCA mede a inflação de uma cesta média do país, mas ninguém gasta igual à média. Este programa compara uma cesta de gastos com o IPCA e mostra qual grupo mais afastou o resultado dela.

![Efeito de cada grupo na inflação da cesta](grafico.png)

A cesta do exemplo é fictícia: um estudante inventado, com valores em [cesta.csv](cesta.csv).

## Como rodar

Precisa só do [uv](https://docs.astral.sh/uv/), que cuida do Python e das bibliotecas.

```
uv run baixar.py       # baixa os dados do IBGE e grava em dados/ipca.db
uv run analise.py      # compara os últimos 12 meses e refaz o gráfico
uv run analise.py 24   # o mesmo, para 24 meses
uv run pytest          # testes
```

Para usar outra cesta, troque os gastos em `cesta.csv`.

## Como funciona

- `baixar.py` só grava se os pesos de cada mês somarem 100 e os nove grupos refizerem o índice geral.
- `sql/` tem as contas: a inflação acumulada por grupo e o efeito de cada grupo.
- `conta.py` leva a cesta até o SQL, e `analise.py` faz o gráfico.

A cesta é fixa: as mesmas compras, aos preços de cada mês. O teste principal usa os pesos oficiais e confere se a conta refaz o IPCA.

## Dados

IBGE, SIDRA, [tabela 7060](https://sidra.ibge.gov.br/tabela/7060): variação e peso mensal dos nove grupos do IPCA, desde janeiro de 2020.
