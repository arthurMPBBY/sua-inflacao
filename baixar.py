"""Baixa o IPCA do IBGE, confere os números e grava em dados/ipca.db.

Se alguma conferência falhar, o programa para e o banco antigo fica como estava.
"""

import json
import math
import sqlite3
import time
from pathlib import Path
from urllib.request import urlopen

PASTA = Path(__file__).parent
BANCO = PASTA / "dados" / "ipca.db"

GERAL = 7169
GRUPOS = {
    7170: "Comida",
    7445: "Casa e contas",
    7486: "Móveis e eletros",
    7558: "Roupa",
    7625: "Transporte",
    7660: "Saúde",
    7712: "Lazer e serviços",
    7766: "Estudo",
    7786: "Celular e internet",
}

# Tabela 7060 da SIDRA. Variável 63 é a variação do mês; 66 é o peso do mês.
# %7C, %5B e %5D são os caracteres | [ ] escritos do jeito que um endereço aceita.
VARIACAO, PESO = "63", "66"
ENDERECO = (
    "https://servicodados.ibge.gov.br/api/v3/agregados/7060/periodos/202001-203012"
    f"/variaveis/{VARIACAO}%7C{PESO}?localidades=N1%5Ball%5D"
    f"&classificacao=315%5B{','.join(str(codigo) for codigo in [GERAL, *GRUPOS])}%5D"
)


def baixar():
    """Pede os dados ao IBGE. O site às vezes falha, então tenta três vezes."""
    for tentativa in range(1, 4):
        try:
            with urlopen(ENDERECO, timeout=40) as resposta:
                return json.load(resposta)
        except OSError:
            if tentativa == 3:
                raise
            time.sleep(3 * tentativa)


def organizar(resposta):
    """Transforma a resposta do IBGE em {variável: {código do grupo: {mês: número}}}."""
    tabela = {}
    for variavel in resposta:
        tabela[variavel["id"]] = {}
        for resultado in variavel["resultados"]:
            codigo = int(next(iter(resultado["classificacoes"][0]["categoria"])))
            serie = resultado["series"][0]["serie"]
            # Mês sem valor vem como texto ("..."), e float() para o programa nesse caso.
            tabela[variavel["id"]][codigo] = {mes: float(valor) for mes, valor in serie.items()}
    return tabela


def exigir(certo, problema):
    if not certo:
        raise ValueError(f"Dados recusados: {problema}")


def mes_seguinte(mes):
    ano, numero = int(mes[:4]), int(mes[4:])
    return f"{ano + 1}01" if numero == 12 else f"{ano}{numero + 1:02}"


def conferir(variacao, peso):
    """Recusa os dados se faltar mês ou se os grupos não refizerem o índice geral."""
    meses = sorted(variacao[GERAL])
    exigir(meses and meses[0] == "202001", "o primeiro mês deveria ser janeiro de 2020")
    for anterior, atual in zip(meses, meses[1:]):
        exigir(atual == mes_seguinte(anterior), f"falta um mês entre {anterior} e {atual}")

    for codigo, nome in GRUPOS.items():
        for serie in (variacao[codigo], peso[codigo]):
            exigir(sorted(serie) == meses, f"{nome} não tem os mesmos meses do índice geral")
            exigir(all(math.isfinite(valor) for valor in serie.values()), f"{nome} tem valor inválido")

    for mes in meses:
        soma = sum(peso[codigo][mes] for codigo in GRUPOS)
        refeito = sum(peso[codigo][mes] * variacao[codigo][mes] for codigo in GRUPOS) / soma
        exigir(abs(soma - 100) < 0.05, f"os pesos de {mes} somam {soma:.4f}")
        exigir(abs(refeito - variacao[GERAL][mes]) < 0.03, f"os grupos de {mes} não refazem o IPCA")


def gravar(variacao, peso, banco=BANCO):
    """Monta um banco novo ao lado e só troca pelo antigo quando ele está completo."""
    banco.parent.mkdir(exist_ok=True)
    novo = banco.with_suffix(".novo")
    novo.unlink(missing_ok=True)

    conexao = sqlite3.connect(novo)
    conexao.executescript((PASTA / "sql" / "tabelas.sql").read_text(encoding="utf-8"))
    conexao.executemany(
        "INSERT INTO grupo (id, ordem, nome) VALUES (?, ?, ?)",
        [(codigo, ordem, nome) for ordem, (codigo, nome) in enumerate(GRUPOS.items(), start=1)],
    )
    conexao.executemany(
        "INSERT INTO ipca_geral (mes, variacao) VALUES (?, ?)",
        variacao[GERAL].items(),
    )
    conexao.executemany(
        "INSERT INTO ipca_grupo (mes, grupo_id, variacao, peso) VALUES (?, ?, ?, ?)",
        [
            (mes, codigo, variacao[codigo][mes], peso[codigo][mes])
            for codigo in GRUPOS
            for mes in variacao[codigo]
        ],
    )
    conexao.commit()
    conexao.close()
    novo.replace(banco)


if __name__ == "__main__":
    tabela = organizar(baixar())
    conferir(tabela[VARIACAO], tabela[PESO])
    gravar(tabela[VARIACAO], tabela[PESO])
    meses = sorted(tabela[VARIACAO][GERAL])
    print(f"IPCA gravado em {BANCO.name}: {len(meses)} meses, de {meses[0]} a {meses[-1]}.")
