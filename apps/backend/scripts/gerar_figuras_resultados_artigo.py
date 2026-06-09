#!/usr/bin/env python3
"""Gera tabela e figura em portugues para a secao 5 do artigo."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[3]
RESULTADOS_DIR = Path(__file__).resolve().parent / "resultados_otimizacao"
SAIDA_FIGURA = ROOT / "assets" / "artigo" / "resultados_cenarios_otimizacao.png"
SAIDA_FIGURA_INCREMENTOS = ROOT / "assets" / "artigo" / "incrementos_sensibilidade_otimizacao.png"
SAIDA_TABELA_MD = RESULTADOS_DIR / "tabela_resultados_artigo.md"


ORDEM_CENARIOS = ["A_base_M1", "B_base_M2", "A2_sens_M1", "B2_sens_M2"]
ROTULOS = {
    "A_base_M1": "A\nM1 base",
    "B_base_M2": "B\nM2 base",
    "A2_sens_M1": "A2\nM1 sens.",
    "B2_sens_M2": "B2\nM2 sens.",
}


def carregar_resultados() -> list[dict[str, str]]:
    linhas: list[dict[str, str]] = []
    for nome_arquivo in ("cenarios_base.csv", "cenarios_sensibilidade.csv"):
        with (RESULTADOS_DIR / nome_arquivo).open(newline="", encoding="utf-8") as arquivo:
            linhas.extend(csv.DictReader(arquivo))
    return sorted(linhas, key=lambda linha: ORDEM_CENARIOS.index(linha["nome"]))


def moeda(valor: float) -> str:
    texto = f"R$ {valor:,.2f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def numero(valor: float, casas: int = 0) -> str:
    texto = f"{valor:,.{casas}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def gerar_tabela_markdown(linhas: list[dict[str, str]]) -> None:
    cabecalho = (
        "| Cenário | Safra | LGD | `volume_max` | Elegíveis | Aprovados | "
        "Volume final | Valor final | Inadimplência física | Preço sombra de `volume_max` |\n"
        "|:---|:---:|---:|---:|---:|---:|---:|---:|---:|---:|\n"
    )
    corpo = []
    for linha in linhas:
        corpo.append(
            "| {cenario} | {safra} | {lgd} | {volume_max} | {elegiveis} | {aprovados} | "
            "{volume_final} | {valor_final} | {inad_fisica} | {preco_sombra} |".format(
                cenario=linha["nome"],
                safra=linha["safra"],
                lgd=numero(float(linha["lgd"]), 2),
                volume_max=moeda(float(linha["volume_max"])),
                elegiveis=numero(float(linha["n_elegiveis"])),
                aprovados=numero(float(linha["n_aprovados"])),
                volume_final=moeda(float(linha["volume_final"])),
                valor_final=moeda(float(linha["valor_lp_final"])),
                inad_fisica=numero(float(linha["inad_fisica_final"]) * 100, 4) + "%",
                preco_sombra=numero(float(linha["preco_sombra_volume"]), 6),
            )
        )
    SAIDA_TABELA_MD.write_text(cabecalho + "\n".join(corpo) + "\n", encoding="utf-8")


def adicionar_rotulos_barras(ax, barras, formatador) -> None:
    for barra in barras:
        altura = barra.get_height()
        ax.annotate(
            formatador(altura),
            xy=(barra.get_x() + barra.get_width() / 2, altura),
            xytext=(0, 5),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=8,
        )


def gerar_figura(linhas: list[dict[str, str]]) -> None:
    nomes = [ROTULOS[linha["nome"]] for linha in linhas]
    volume = [float(linha["volume_final"]) for linha in linhas]
    valor = [float(linha["valor_lp_final"]) for linha in linhas]
    elegiveis = [float(linha["n_elegiveis"]) for linha in linhas]
    aprovados = [float(linha["n_aprovados"]) for linha in linhas]
    preco_sombra = [float(linha["preco_sombra_volume"]) for linha in linhas]

    cores = ["#0B5CAD", "#2A9D8F", "#7A5195", "#E76F51"]
    fig, eixos = plt.subplots(2, 2, figsize=(12, 8), dpi=180)
    fig.suptitle("Resultados dos cenários de otimização", fontsize=15, fontweight="bold")

    ax = eixos[0][0]
    barras = ax.bar(nomes, volume, color=cores)
    ax.set_title("Volume final aprovado")
    ax.set_ylabel("Reais")
    ax.set_ylim(0, max(volume) * 1.18)
    ax.grid(axis="y", alpha=0.25)
    adicionar_rotulos_barras(ax, barras, lambda valor: moeda(valor).replace(",00", ""))

    ax = eixos[0][1]
    barras = ax.bar(nomes, valor, color=cores)
    ax.set_title("Valor final da função objetivo")
    ax.set_ylabel("Reais")
    ax.set_ylim(0, max(valor) * 1.18)
    ax.grid(axis="y", alpha=0.25)
    adicionar_rotulos_barras(ax, barras, lambda valor: moeda(valor))

    ax = eixos[1][0]
    barras_elegiveis = ax.bar(nomes, elegiveis, color="#537188", label="Elegíveis")
    ax.set_title("Clientes elegíveis")
    ax.set_ylabel("Clientes")
    ax.set_ylim(0, max(elegiveis) * 1.18)
    ax.grid(axis="y", alpha=0.25)
    adicionar_rotulos_barras(ax, barras_elegiveis, lambda valor: numero(valor))

    ax2 = ax.twinx()
    ax2.plot(nomes, aprovados, color="#C1121F", marker="o", linewidth=2.2, label="Aprovados")
    ax2.set_ylabel("Aprovados")
    ax2.set_ylim(0, max(aprovados) + 3)
    for indice, aprovado in enumerate(aprovados):
        ax2.annotate(numero(aprovado), (indice, aprovado), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=8)
    linhas_legenda, labels = ax.get_legend_handles_labels()
    linhas_legenda2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(linhas_legenda + linhas_legenda2, labels + labels2, loc="upper left", frameon=False)

    ax = eixos[1][1]
    barras = ax.bar(nomes, preco_sombra, color=cores)
    ax.set_title("Preço sombra da restrição de volume")
    ax.set_ylabel("Ganho marginal estimado")
    ax.set_ylim(0, max(preco_sombra) * 1.2)
    ax.grid(axis="y", alpha=0.25)
    adicionar_rotulos_barras(ax, barras, lambda valor: numero(valor, 4))

    for ax in eixos.flat:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.tick_params(axis="x", labelsize=9)

    fig.text(
        0.5,
        0.01,
        "Fonte: elaborado pelos autores a partir dos resultados agregados dos cenários A, B, A2 e B2.",
        ha="center",
        fontsize=9,
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.95])
    SAIDA_FIGURA.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(SAIDA_FIGURA, bbox_inches="tight")
    plt.close(fig)


def gerar_figura_incrementos(linhas: list[dict[str, str]]) -> None:
    por_nome = {linha["nome"]: linha for linha in linhas}
    pares = [
        ("M1: A2 - A", por_nome["A_base_M1"], por_nome["A2_sens_M1"]),
        ("M2: B2 - B", por_nome["B_base_M2"], por_nome["B2_sens_M2"]),
    ]
    nomes = [par[0] for par in pares]
    delta_valor = [
        float(sens["valor_lp_final"]) - float(base["valor_lp_final"])
        for _, base, sens in pares
    ]
    delta_volume = [
        float(sens["volume_final"]) - float(base["volume_final"])
        for _, base, sens in pares
    ]

    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=180)
    cores = ["#0B5CAD", "#2A9D8F"]
    barras = ax.bar(nomes, delta_valor, color=cores)
    ax.set_title("Incremento de valor final nos cenários de sensibilidade", fontweight="bold")
    ax.set_ylabel("Ganho no valor final (R$)")
    ax.set_ylim(0, max(delta_valor) * 1.25)
    ax.grid(axis="y", alpha=0.25)
    adicionar_rotulos_barras(ax, barras, lambda valor: moeda(valor))

    for indice, volume in enumerate(delta_volume):
        ax.annotate(
            f"+{moeda(volume).replace(',00', '')} em volume",
            xy=(indice, delta_valor[indice] * 0.5),
            ha="center",
            va="center",
            fontsize=9,
            color="white",
            fontweight="bold",
        )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.text(
        0.5,
        0.01,
        "Fonte: elaborado pelos autores a partir dos resultados agregados dos cenários A, B, A2 e B2.",
        ha="center",
        fontsize=8.5,
    )
    fig.tight_layout(rect=[0, 0.05, 1, 1])
    SAIDA_FIGURA_INCREMENTOS.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(SAIDA_FIGURA_INCREMENTOS, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    linhas = carregar_resultados()
    gerar_tabela_markdown(linhas)
    gerar_figura(linhas)
    gerar_figura_incrementos(linhas)
    print(f"Figura salva em: {SAIDA_FIGURA}")
    print(f"Figura de incrementos salva em: {SAIDA_FIGURA_INCREMENTOS}")
    print(f"Tabela Markdown salva em: {SAIDA_TABELA_MD}")


if __name__ == "__main__":
    main()
