"""Treinador das árvores: gera exemplos sintéticos a partir do catálogo do domínio.

O catálogo (app/dominio/vestuario/catalogo.py) é o gabarito: quando um cenário aceita
várias peças, uma delas é sorteada como "resposta certa". Os votos dos usuários
mudam o peso desse sorteio (ver peso_da_peca).
"""
import itertools
import random

import numpy as np
import pandas as pd

from app.dominio.vestuario import ESTILOS, GENEROS, NADA, TEMP_MAX, TEMP_MIN, Cenario, peca_valida, pecas_validas
from app.infraestrutura.ml.arvores import PARTES, SEED, ArvoresEstilista, preparar_dados_entrada

# 60 mil exemplos dão ~14 por cenário: o suficiente para a árvore separar preferências
# por gênero vindas dos votos (com 20 mil, um voto de um gênero vazava para os outros).
N_EXEMPLOS = 60000
# Peso de cada voto no sorteio do gabarito: peso = 1 + PESO_VOTO * (👍 - 👎), nunca abaixo de PESO_MINIMO.
PESO_VOTO = 1.0
PESO_MINIMO = 0.05


def gerar_exemplos(n_exemplos=N_EXEMPLOS, seed=None, preferencias=None):
    """Sorteia cenários (temperatura, gênero, estilo) e usa o catálogo como gabarito.

    Quando há mais de uma peça válida, sorteia uma delas como "resposta certa".
    preferencias: {(estilo, genero, clima, parte, peça): saldo de votos} vindo dos usuários
    (app.dominio.feedback.saldo_por_peca). Sem votos, todas as peças válidas têm a mesma chance.
    Retorna (X, df): X são as entradas numéricas; df tem uma linha por exemplo com
    o cenário, a peça sorteada (real_<parte>) e todas as peças válidas (validos_<parte>).
    """
    rng = random.Random(seed)
    linhas, X = [], []

    for _ in range(n_exemplos):
        temp = rng.randint(TEMP_MIN, TEMP_MAX)
        gen = rng.choice(GENEROS)
        est = rng.choice(ESTILOS)

        cenario = Cenario(temp, gen, est)
        gabarito, clima = pecas_validas(cenario), cenario.faixa_clima.value
        validos = {
            parte: [p for p in gabarito[parte] if p in catalogo] or [NADA]
            for parte, catalogo in PARTES.items()
        }
        if validos["cima"] == [NADA] or validos["baixo"] == [NADA]:
            continue  # cenário sem peça no catálogo (não deve acontecer: ver cobertura_catalogo)

        linha = {"temperatura": temp, "clima_regra": clima, "genero": gen, "estilo": est,
                 "cenario_id": f"{temp}|{gen}|{est}"}
        for parte, opcoes in validos.items():
            pesos = [peso_da_peca(preferencias, est, gen, clima, parte, p) for p in opcoes]
            linha[f"real_{parte}"] = rng.choices(opcoes, weights=pesos)[0]
            linha[f"validos_{parte}"] = " | ".join(sorted(opcoes))
        linhas.append(linha)
        X.append(preparar_dados_entrada(temp, gen, est)[0])

    return np.array(X), pd.DataFrame(linhas)


def peso_da_peca(preferencias, estilo, genero, clima, parte, peca):
    if not preferencias:
        return 1.0
    saldo = preferencias.get((estilo, genero, clima, parte, peca), 0)
    return max(PESO_MINIMO, 1.0 + PESO_VOTO * saldo)


def rotulos(df):
    """Peça "certa" de cada parte: {"cima": [...], "baixo": [...], "casaco": [...]}"""
    return {parte: df[f"real_{parte}"].values for parte in PARTES}


def validar_todos_cenarios(modelo):
    """Testa o modelo em TODOS os cenários possíveis (cada grau de TEMP_MIN a TEMP_MAX,
    cada gênero e cada estilo) e conta quantos looks respeitam o catálogo.

    Retorna (taxa_look_valido, lista_de_falhas).
    """
    cenarios = list(itertools.product(range(TEMP_MIN, TEMP_MAX + 1), GENEROS, ESTILOS))
    X = np.vstack([preparar_dados_entrada(*c)[0] for c in cenarios])
    previsto = modelo.predict(X)
    falhas = []
    for i, (temp, gen, est) in enumerate(cenarios):
        validas = pecas_validas(Cenario(temp, gen, est))
        for parte in PARTES:
            peca = previsto[parte][i]
            if not peca_valida(validas, parte, peca):
                falhas.append({"temperatura": temp, "genero": gen, "estilo": est, "parte": parte, "previsto": peca})
    n_looks_invalidos = len({(f["temperatura"], f["genero"], f["estilo"]) for f in falhas})
    return 1 - n_looks_invalidos / len(cenarios), falhas


class TreinadorArvores:
    """Implementa a porta Treinador usada pelo caso de uso TreinarEstilista."""

    def __init__(self, n_exemplos=N_EXEMPLOS, seed=SEED):
        self.n_exemplos = n_exemplos
        self.seed = seed

    def treinar(self, preferencias: dict) -> ArvoresEstilista:
        X, df = gerar_exemplos(self.n_exemplos, seed=self.seed, preferencias=preferencias)
        if len(X) == 0:
            raise RuntimeError("Nenhum exemplo gerado: confira o catálogo em app/dominio/vestuario/catalogo.py.")
        return ArvoresEstilista().fit(X, rotulos(df))

    def validar(self, modelo: ArvoresEstilista) -> tuple[float, list[dict]]:
        return validar_todos_cenarios(modelo)
