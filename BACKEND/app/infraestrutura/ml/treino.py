"""Treina as árvores de decisão com dados sintéticos gerados a partir de app/ml/regras.py.

Uso (a partir da pasta BACKEND):  python -m app.ml.treino
"""
import itertools
import random

import joblib
import numpy as np
import pandas as pd

from app import config
from app.ml.modelo import ESTILOS, GENEROS, PARTES, SEED, Estilista, preparar_dados_entrada
from app.ml.regras import filtrar

# 60 mil exemplos dão ~14 por cenário: o suficiente para a árvore separar preferências
# por gênero vindas dos votos (com 20 mil, um voto de um gênero vazava para os outros).
N_EXEMPLOS = 60000
# Peso de cada voto no sorteio do gabarito: peso = 1 + PESO_VOTO * (👍 - 👎), nunca abaixo de PESO_MINIMO.
PESO_VOTO = 1.0
PESO_MINIMO = 0.05
# Mesma faixa aceita pela API (/recomendar/?temp=...): o modelo não precisa extrapolar.
TEMP_MIN, TEMP_MAX = -20, 50


def gerar_exemplos(n_exemplos=N_EXEMPLOS, seed=None, preferencias=None):
    """Sorteia cenários (temperatura, gênero, estilo) e usa o catálogo de regras como gabarito.

    Quando há mais de uma peça válida, sorteia uma delas como "resposta certa".
    preferencias: {(estilo, genero, clima, parte, peça): saldo de votos} vindo dos usuários
    (app/services/feedback.py). Sem votos, todas as peças válidas têm a mesma chance.
    Retorna (X, df): X são as entradas numéricas; df tem uma linha por exemplo com
    o cenário, a peça sorteada (real_<parte>) e todas as peças válidas (validos_<parte>).
    """
    rng = random.Random(seed)
    linhas, X = [], []

    for _ in range(n_exemplos):
        temp = rng.randint(TEMP_MIN, TEMP_MAX)
        gen = rng.choice(GENEROS)
        est = rng.choice(ESTILOS)

        gabarito, clima = filtrar(None, temp, gen, est)
        validos = {
            parte: [p for p in gabarito[parte] if p in catalogo] or ["Nada"]
            for parte, catalogo in PARTES.items()
        }
        if validos["cima"] == ["Nada"] or validos["baixo"] == ["Nada"]:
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
    cada gênero e cada estilo) e conta quantos looks respeitam o catálogo de regras.

    Retorna (taxa_look_valido, lista_de_falhas).
    """
    cenarios = list(itertools.product(range(TEMP_MIN, TEMP_MAX + 1), GENEROS, ESTILOS))
    X = np.vstack([preparar_dados_entrada(*c)[0] for c in cenarios])
    previsto = modelo.predict(X)
    falhas = []
    for i, (temp, gen, est) in enumerate(cenarios):
        gabarito, _ = filtrar(None, temp, gen, est)
        for parte in PARTES:
            peca = previsto[parte][i]
            valida = peca in gabarito[parte] or (peca == "Nada" and not gabarito[parte])
            if not valida:
                falhas.append({"temperatura": temp, "genero": gen, "estilo": est, "parte": parte, "previsto": peca})
    n_looks_invalidos = len({(f["temperatura"], f["genero"], f["estilo"]) for f in falhas})
    return 1 - n_looks_invalidos / len(cenarios), falhas


def treinar_agora(caminho_saida=None, usar_votos=True):
    from app.services import feedback  # import local evita ciclo treino <-> feedback

    print("🌳 [Árvore de Decisão] Iniciando treinamento...")
    votos = feedback.carregar_votos() if usar_votos else []
    print(f" Votos de usuários incorporados: {len(votos)}")
    X, df = gerar_exemplos(seed=SEED, preferencias=feedback.saldo_por_peca(votos))
    if len(X) == 0:
        print(" Erro: Não foi possível gerar dados. Verifique a compatibilidade entre app/ml/regras.py e app/ml/modelo.py")
        return

    print(f" Treinando árvores com {len(X)} exemplos...")
    modelo = Estilista().fit(X, rotulos(df))

    taxa, falhas = validar_todos_cenarios(modelo)
    print(f" Looks válidos em todos os cenários ({TEMP_MIN}°C a {TEMP_MAX}°C x gêneros x estilos): {taxa * 100:.1f}%")
    for f in falhas[:10]:
        print(f"   ⚠ {f}")

    caminho_saida = caminho_saida or config.MODEL_PATH
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(modelo, caminho_saida)
    print(f" Árvores treinadas e salvas em {caminho_saida}")


if __name__ == "__main__":
    treinar_agora()
