import math

import pytest

from baixar import GERAL, GRUPOS, PASTA, conferir
from conta import abrir, comparar, ipca_oficial, ler_cesta, pesos_oficiais


@pytest.fixture
def banco():
    conexao = abrir()
    yield conexao
    conexao.close()


def total_de_meses(banco):
    return banco.execute("SELECT COUNT(*) FROM ipca_geral").fetchone()[0]


def test_com_os_pesos_oficiais_a_conta_refaz_o_ipca(banco):
    # O IBGE publica com duas casas, então cada mês erra uns 0,003 ponto. Os erros às vezes se
    # cancelam, por isso o total cresce com a raiz do número de meses. A folga é de cinco vezes isso.
    for meses in range(1, total_de_meses(banco) + 1):
        oficial = ipca_oficial(banco, meses)
        margem = 5 * 0.003 * math.sqrt(meses) * (1 + oficial / 100)
        refeito = comparar(banco, pesos_oficiais(banco), meses)["sua"]
        assert abs(refeito - oficial) <= margem, f"{meses} meses: {refeito} e {oficial}"


def test_quem_gasta_com_uma_coisa_so_tem_a_inflacao_dela(banco):
    so_comida = {codigo: 500 if codigo == 7170 else 0 for codigo in GRUPOS}
    resultado = comparar(banco, so_comida, 12)
    comida = next(grupo for grupo in resultado["grupos"] if grupo["nome"] == "Comida")
    assert resultado["sua"] == pytest.approx(comida["alta"])


def test_dobrar_todos_os_gastos_nao_muda_a_inflacao(banco):
    cesta = ler_cesta(PASTA / "cesta.csv")
    dobro = {codigo: 2 * gasto for codigo, gasto in cesta.items()}
    assert comparar(banco, dobro, 12)["sua"] == pytest.approx(comparar(banco, cesta, 12)["sua"])


def test_os_efeitos_somam_a_diferenca_para_o_pais(banco):
    resultado = comparar(banco, ler_cesta(PASTA / "cesta.csv"), 24)
    efeitos = [grupo["efeito"] for grupo in resultado["grupos"]]
    assert None not in efeitos, "falta a fórmula do efeito em sql/efeito_por_grupo.sql"
    assert sum(efeitos) == pytest.approx(resultado["sua"] - resultado["pais"])


def test_pesar_mais_so_importa_se_o_grupo_subiu_diferente_da_media(banco):
    # A soma sozinha não pega uma fórmula que esquece de descontar a média.
    resultado = comparar(banco, ler_cesta(PASTA / "cesta.csv"), 12)
    for grupo in resultado["grupos"]:
        assert grupo["efeito"] is not None, "falta a fórmula do efeito em sql/efeito_por_grupo.sql"
        pesa_mais = grupo["sua_fatia"] > grupo["fatia_pais"]
        subiu_mais = grupo["alta"] > resultado["pais"]
        assert (grupo["efeito"] > 0) == (pesa_mais == subiu_mais), grupo["nome"]


def test_cesta_vazia_e_recusada(banco):
    with pytest.raises(ValueError):
        comparar(banco, dict.fromkeys(GRUPOS, 0), 12)


def test_mes_faltando_e_recusado():
    serie = {"202001": 0.1, "202003": 0.1}
    variacao = {codigo: serie for codigo in [GERAL, *GRUPOS]}
    with pytest.raises(ValueError, match="falta um mês"):
        conferir(variacao, variacao)
