"""Treinador das árvores: gera exemplos a partir do catálogo e das regras de estilismo do domínio.

Para cada cenário sorteado (temperatura, gênero, estilo), o gabarito é um LOOK INTEIRO
sorteado entre todas as combinações válidas do catálogo, com chance proporcional à sua
pontuação de estilismo (app/dominio/vestuario/estilismo.py): o look certo para o clima, o
estilo e o gênero sai quase sempre, e looks quase tão bons aparecem de vez em quando.
Os votos dos usuários entram na pontuação e mudam essas chances.
"""
import itertools

import numpy as np
import pandas as pd

from app.dominio.vestuario import (
    CATALOGO,
    ESTILOS,
    GENEROS,
    NADA,
    TEMP_MAX,
    TEMP_MIN,
    Cenario,
    peca_valida,
    pecas_validas,
)
from app.dominio.vestuario.estilismo import pontuacao_conjunto, pontuacao_peca
from app.infraestrutura.ml.arvores import PARTES, SEED, ArvoresEstilista, preparar_dados_entrada

# 60 mil exemplos dão ~20 por cenário (71 temperaturas x 3 gêneros x 14 estilos).
N_EXEMPLOS = 60000
# "Temperatura" do sorteio: quanto menor, mais o gabarito fica no look de maior pontuação.
# Com 0,35, um look 0,5 ponto pior sai ~4x menos que o melhor.
TEMPERATURA_SORTEIO = 0.35


class _Gabarito:
    """Distribuição de looks de cada cenário, calculada uma vez e reaproveitada."""

    def __init__(self, preferencias: dict | None):
        self.preferencias = preferencias or {}
        self._conjuntos: dict = {}   # (estilo, gênero, clima) -> pontuação de cada combinação
        self._cenarios: dict = {}    # (temp, gênero, estilo) -> (opções, probabilidades acumuladas)

    def opcoes(self, cenario: Cenario):
        chave = (cenario.temperatura, cenario.genero, cenario.estilo)
        if chave not in self._cenarios:
            self._cenarios[chave] = self._calcular(cenario)
        return self._cenarios[chave]

    def _calcular(self, cenario: Cenario):
        validas = pecas_validas(cenario)
        pecas = {parte: [CATALOGO[n] for n in validas[parte]] for parte in PARTES}
        if not pecas["casaco"]:
            pecas["casaco"] = [None]  # sem casaco no cenário: a resposta é "Nada"

        chave = (cenario.estilo, cenario.genero, cenario.faixa_clima)
        if chave not in self._conjuntos:
            self._conjuntos[chave] = np.array([
                pontuacao_conjunto(cenario.estilo, [p for p in combinacao if p is not None])
                for combinacao in itertools.product(pecas["cima"], pecas["baixo"], pecas["casaco"])
            ]).reshape(len(pecas["cima"]), len(pecas["baixo"]), len(pecas["casaco"]))

        por_peca = {
            parte: np.array([0.0 if p is None else pontuacao_peca(cenario, p, self.preferencias) for p in lista])
            for parte, lista in pecas.items()
        }
        pontos = (self._conjuntos[chave] + por_peca["cima"][:, None, None]
                  + por_peca["baixo"][None, :, None] + por_peca["casaco"][None, None, :])

        pesos = np.exp((pontos.ravel() - pontos.max()) / TEMPERATURA_SORTEIO)
        nomes = {parte: [p.nome if p else NADA for p in lista] for parte, lista in pecas.items()}
        return nomes, pontos.shape, np.cumsum(pesos / pesos.sum()), validas

    def sortear(self, cenario: Cenario, rng: np.random.Generator) -> dict[str, str]:
        nomes, forma, acumulada, _ = self.opcoes(cenario)
        indice = min(int(np.searchsorted(acumulada, rng.random())), len(acumulada) - 1)
        i, j, k = np.unravel_index(indice, forma)
        return {"cima": nomes["cima"][i], "baixo": nomes["baixo"][j], "casaco": nomes["casaco"][k]}


def gerar_exemplos(n_exemplos=N_EXEMPLOS, seed=None, preferencias=None):
    """Sorteia cenários (temperatura, gênero, estilo) e, para cada um, um look do gabarito.

    preferencias: {(estilo, genero, clima, parte, peça): saldo de votos} vindo dos usuários
    (app.dominio.feedback.saldo_por_peca). Sem votos, só as regras de estilismo decidem.
    Retorna (X, df): X são as entradas numéricas; df tem uma linha por exemplo com
    o cenário, o look sorteado (real_<parte>) e todas as peças válidas (validos_<parte>).
    """
    rng = np.random.default_rng(seed)
    gabarito = _Gabarito(preferencias)
    temps = rng.integers(TEMP_MIN, TEMP_MAX + 1, n_exemplos)
    generos = rng.integers(0, len(GENEROS), n_exemplos)
    estilos = rng.integers(0, len(ESTILOS), n_exemplos)

    linhas, X = [], []
    for temp, g, e in zip(temps.tolist(), generos.tolist(), estilos.tolist()):
        gen, est = GENEROS[g], ESTILOS[e]
        cenario = Cenario(temp, gen, est)
        look = gabarito.sortear(cenario, rng)
        validas = gabarito.opcoes(cenario)[3]

        linha = {"temperatura": temp, "clima_regra": cenario.faixa_clima.value, "genero": gen, "estilo": est,
                 "cenario_id": f"{temp}|{gen}|{est}"}
        for parte in PARTES:
            linha[f"real_{parte}"] = look[parte]
            linha[f"validos_{parte}"] = " | ".join(sorted(validas[parte] or [NADA]))
        linhas.append(linha)
        X.append(preparar_dados_entrada(temp, gen, est)[0])

    return np.array(X), pd.DataFrame(linhas)


def rotulos(df):
    """Peça "certa" de cada parte: {"cima": [...], "baixo": [...], "casaco": [...]}"""
    return {parte: df[f"real_{parte}"].values for parte in PARTES}


def todos_os_cenarios():
    return list(itertools.product(range(TEMP_MIN, TEMP_MAX + 1), GENEROS, ESTILOS))


def validar_todos_cenarios(modelo):
    """Testa o modelo em TODOS os cenários possíveis (cada grau de TEMP_MIN a TEMP_MAX,
    cada gênero e cada estilo) e conta quantos looks respeitam o catálogo.

    Retorna (taxa_look_valido, lista_de_falhas).
    """
    cenarios = todos_os_cenarios()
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


def concordancia_com_estilista(modelo, preferencias=None):
    """Em quantos cenários o modelo escolhe exatamente o look de maior pontuação das regras.

    Retorna (taxa_look_inteiro, {parte: taxa}). Mede se as árvores aprenderam o estilismo,
    e não só a respeitar o catálogo.
    """
    gabarito = _Gabarito(preferencias)
    cenarios = todos_os_cenarios()
    X = np.vstack([preparar_dados_entrada(*c)[0] for c in cenarios])
    previsto = modelo.predict(X)
    acertos = {parte: 0 for parte in PARTES}
    inteiros = 0
    for i, (temp, gen, est) in enumerate(cenarios):
        nomes, forma, acumulada, _ = gabarito.opcoes(Cenario(temp, gen, est))
        melhor = np.unravel_index(int(np.argmax(np.diff(acumulada, prepend=0.0))), forma)
        certo = [previsto[parte][i] == nomes[parte][j] for parte, j in zip(PARTES, melhor)]
        for parte, ok in zip(PARTES, certo):
            acertos[parte] += ok
        inteiros += all(certo)
    n = len(cenarios)
    return inteiros / n, {parte: acertos[parte] / n for parte in PARTES}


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
