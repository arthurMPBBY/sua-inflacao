"""Liga a cesta de gastos às consultas em SQL. A conta mesmo acontece na pasta sql/."""

import csv
import math
import sqlite3
from pathlib import Path

from baixar import BANCO, GRUPOS, PASTA


def abrir(banco=BANCO):
    if not Path(banco).exists():
        raise SystemExit("Ainda não há dados. Rode antes: uv run baixar.py")
    return sqlite3.connect(banco)


def ler_cesta(arquivo):
    """Lê o CSV e devolve {código do grupo: gasto em reais}."""
    with open(arquivo, encoding="utf-8", newline="") as linhas:
        return {int(linha["grupo_id"]): float(linha["gasto"]) for linha in csv.DictReader(linhas)}


def pesos_oficiais(conexao):
    """A cesta média do país: os pesos do último mês."""
    return dict(conexao.execute(
        "SELECT grupo_id, peso FROM ipca_grupo WHERE mes = (SELECT MAX(mes) FROM ipca_geral)"
    ))


def ipca_oficial(conexao, meses):
    """O IPCA acumulado, em %, a partir do índice que o IBGE publica."""
    linhas = conexao.execute("SELECT variacao FROM ipca_geral ORDER BY mes DESC LIMIT ?", (meses,))
    return 100 * (math.prod(1 + variacao / 100 for (variacao,) in linhas) - 1)


def comparar(conexao, cesta, meses):
    """Devolve a inflação da cesta, a do país e uma linha por grupo, tudo em %."""
    if set(cesta) != set(GRUPOS):
        raise ValueError("a cesta precisa ter os nove grupos, sem faltar nem sobrar")
    if not all(math.isfinite(gasto) and gasto >= 0 for gasto in cesta.values()) or sum(cesta.values()) == 0:
        raise ValueError("os gastos não podem ser negativos nem todos zero")
    total = conexao.execute("SELECT COUNT(*) FROM ipca_geral").fetchone()[0]
    if not 1 <= meses <= total:
        raise ValueError(f"o período vai de 1 a {total} meses")

    # Tabela temporária: some quando a conexão fecha, então a cesta nunca fica no banco.
    conexao.execute("CREATE TEMP TABLE IF NOT EXISTS cesta (grupo_id INTEGER PRIMARY KEY, gasto REAL)")
    conexao.execute("DELETE FROM cesta")
    conexao.executemany("INSERT INTO cesta VALUES (?, ?)", cesta.items())

    consulta = (PASTA / "sql" / "efeito_por_grupo.sql").read_text(encoding="utf-8")
    colunas = ("nome", "alta", "sua_fatia", "fatia_pais", "efeito")
    grupos = [dict(zip(colunas, linha)) for linha in conexao.execute(consulta, {"meses": meses})]
    return {
        "sua": sum(grupo["sua_fatia"] * grupo["alta"] for grupo in grupos) / 100,
        "pais": sum(grupo["fatia_pais"] * grupo["alta"] for grupo in grupos) / 100,
        "grupos": grupos,
    }
