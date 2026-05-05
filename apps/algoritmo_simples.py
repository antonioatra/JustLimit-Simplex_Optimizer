# Comecando aqui, meu py ta enferrujado entao pode ter coisa errada, por enquanto vou fazer na moral

import csv
import math

taxa_utilizacao = 0.75
taxa_interchange = 0.0175
lgd = 0.60
li_min = 200
li_max = 25000
m_limite = 50
pd_maxima = 0.15


def arquivo(caminho):
    clientes = []
    with open(caminho, mode="r", encoding="utf-8") as arquivo:
        leitor = csv.DictReader(arquivo)

        for linha in leitor:
            clientes.append(linha)
    
    return clientes


# RESTRICOES


# FUNCAO OBJETIVO // SOLUCAO


if __name__ == "algoritmo_simples":
    caminho = "apps/base_ref_M1_v2_amostra.csv"
        