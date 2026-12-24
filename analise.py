"""Compara a cesta de cesta.csv com o IPCA e desenha o efeito de cada grupo."""

import sys

import matplotlib

matplotlib.use("Agg")  # só grava o arquivo, sem abrir janela
import matplotlib.pyplot as plt

from baixar import PASTA
from conta import abrir, comparar, ipca_oficial, ler_cesta

MAIS, MENOS = "#ec4647", "#257de0"  # vermelho encarece a cesta, azul alivia
TINTA, TINTA_FRACA = "#191919", "#666666"


def numero(valor, casas=2, sinal=False):
    """Escreve o número com vírgula, como no Brasil."""
    return f"{valor:{'+' if sinal else ''}.{casas}f}".replace(".", ",")


def desenhar(resultado, meses, arquivo):
    grupos = sorted(resultado["grupos"], key=lambda grupo: grupo["efeito"])
    nomes = [grupo["nome"] for grupo in grupos]
    efeitos = [grupo["efeito"] for grupo in grupos]

    figura, eixo = plt.subplots(figsize=(9, 5.4), layout="constrained")
    barras = eixo.barh(nomes, efeitos, height=0.6, color=[MAIS if efeito > 0 else MENOS for efeito in efeitos])
    eixo.bar_label(barras, [numero(efeito, sinal=True) for efeito in efeitos], padding=5, color=TINTA)
    eixo.axvline(0, color=TINTA_FRACA, linewidth=1)
    eixo.margins(x=0.15)
    eixo.spines[:].set_visible(False)
    eixo.tick_params(length=0, labelcolor=TINTA)
    eixo.set_xticks([])
    eixo.set_xlabel("Efeito na inflação da cesta, em pontos percentuais", color=TINTA_FRACA)
    figura.suptitle(
        f"Em {meses} meses, a cesta subiu {numero(resultado['sua'])}% e a média do país, {numero(resultado['pais'])}%",
        x=0.02, ha="left", fontsize=14, fontweight="bold", color=TINTA,
    )
    eixo.set_title("Vermelho: puxou a cesta para cima da média. Azul: puxou para baixo.",
                   loc="left", fontsize=10, color=TINTA_FRACA)
    figura.savefig(arquivo, dpi=150)
    plt.close(figura)


def main():
    meses = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    conexao = abrir()
    resultado = comparar(conexao, ler_cesta(PASTA / "cesta.csv"), meses)
    if any(grupo["efeito"] is None for grupo in resultado["grupos"]):
        raise SystemExit("Falta a fórmula do efeito em sql/efeito_por_grupo.sql")

    print(f"Últimos {meses} meses")
    print(f"  Cesta:         {numero(resultado['sua'])}%")
    print(f"  Média do país: {numero(resultado['pais'])}% (IPCA oficial: {numero(ipca_oficial(conexao, meses))}%)")
    maior = max(resultado["grupos"], key=lambda grupo: abs(grupo["efeito"]))
    print(f"  O que mais afastou: {maior['nome']}, {numero(maior['efeito'], sinal=True)} ponto percentual")
    conexao.close()

    desenhar(resultado, meses, PASTA / "grafico.png")
    print("Gráfico gravado em grafico.png")


if __name__ == "__main__":
    main()
