"""Modelo de recomendação: três Árvores de Decisão (scikit-learn) encadeadas, uma por parte do look.

Como funciona, em resumo:
  - Entrada (features): temperatura + gênero + estilo.
  - Cadeia de árvores: a árvore de cima escolhe a parte de cima; a de baixo recebe também as
    características da parte de cima escolhida (aquecimento, formalidade e se é jeans); a do
    casaco recebe as das duas. Assim cada árvore sabe o que já está no look e aprende
    combinações (social com social, nada de jeans com jeans com jeans), não só peças soltas.
  - Cada árvore aprende perguntas como "temperatura <= 14.5?" ou "a parte de cima é jeans?" e,
    no fim do caminho (folha), dá a chance de cada peça.
  - O catálogo é o limite: entre as peças que a folha conhece, fica a mais provável que
    o catálogo permite no cenário (gênero, estilo e clima). Ex.: nunca uma saia no look masculino.
  - Diferente de uma rede neural, dá para LER as regras aprendidas (ver scripts/visualizar_arvore.py).

Implementa a porta app.dominio.recomendacao.portas.Estilista (prever / explicar).
"""
from functools import lru_cache

import numpy as np
from sklearn.tree import DecisionTreeClassifier

from app.dominio.vestuario import (
    CATALOGO,
    ESTILOS,
    GENEROS,
    NADA,
    PECAS_POR_PARTE,
    Cenario,
    FaixaClima,
    Look,
    melhor_look,
    peca_valida,
    pecas_validas,
)

# Muda quando o formato do modelo salvo muda: modelos de versão antiga são retreinados.
VERSAO = 2

# Catálogo de respostas de cada árvore (vem do domínio).
PARTES = PECAS_POR_PARTE
ROUPAS_CIMA = PECAS_POR_PARTE["cima"]
ROUPAS_BAIXO = PECAS_POR_PARTE["baixo"]
ROUPAS_CASACO = PECAS_POR_PARTE["casaco"]

# Nome de cada coluna da entrada (aparece nas regras da árvore).
FEATURES = ["temperatura"] + [f"genero_{g}" for g in GENEROS] + [f"estilo_{e}" for e in ESTILOS]

# Cadeia: o que cada árvore já sabe do look, e quais características das peças anteriores ela vê.
ANTERIORES = {"cima": (), "baixo": ("cima",), "casaco": ("cima", "baixo")}
ATRIBUTOS_DA_PECA = ("aquecimento", "formalidade", "jeans")
FEATURES_POR_PARTE = {
    parte: FEATURES + [f"{anterior}_{atributo}" for anterior in ANTERIORES[parte] for atributo in ATRIBUTOS_DA_PECA]
    for parte in PARTES
}

# Hiperparâmetros da árvore
MAX_DEPTH = None       # sem limite fixo de perguntas: quem controla o tamanho é o MIN_SAMPLES_LEAF
MIN_SAMPLES_LEAF = 50  # cada folha precisa de pelo menos 50 exemplos: média o sorteio do gabarito em vez de decorá-lo
SEED = 42


def preparar_dados_entrada(temp, genero, estilo):
    """Transforma (temperatura, gênero, estilo) em uma linha numérica.

    - Temperatura entra como está: árvores não precisam de normalização.
    - Gênero e estilo viram "one-hot": uma coluna 0/1 para cada opção.
    """
    g_vec = [1 if genero == g else 0 for g in GENEROS]
    s_vec = [1 if estilo == e else 0 for e in ESTILOS]
    return np.array([[float(temp)] + g_vec + s_vec], dtype=float)


def _entrada(cenario: Cenario):
    return preparar_dados_entrada(cenario.temperatura, cenario.genero, cenario.estilo)


def _cenario_da_linha(linha) -> Cenario:
    """Desfaz preparar_dados_entrada: a linha numérica volta a ser um Cenario."""
    n_gen = len(GENEROS)
    genero = GENEROS[int(np.argmax(linha[1:1 + n_gen]))]
    estilo = ESTILOS[int(np.argmax(linha[1 + n_gen:1 + n_gen + len(ESTILOS)]))]
    return Cenario(float(linha[0]), genero, estilo)


@lru_cache(maxsize=None)
def _atributos(nome_peca: str) -> tuple[float, float, float]:
    peca = CATALOGO.get(nome_peca)
    if peca is None:  # "Nada"
        return (0.0, 0.0, 0.0)
    return (float(peca.aquecimento), float(peca.formalidade), 1.0 if peca.jeans else 0.0)


@lru_cache(maxsize=None)
def _validas(faixa: FaixaClima, genero: str, estilo: str) -> dict[str, list[str]]:
    # A validade só depende da faixa de clima, então qualquer temperatura da faixa serve.
    temperatura = {FaixaClima.QUENTE: 30, FaixaClima.AMENO: 18, FaixaClima.FRIO: 12, FaixaClima.MUITO_FRIO: 0}[faixa]
    return pecas_validas(Cenario(temperatura, genero, estilo))


class ArvoresEstilista:
    """Agrupa as três árvores de decisão encadeadas (cima -> baixo -> casaco)."""

    def __init__(self, max_depth=MAX_DEPTH, min_samples_leaf=MIN_SAMPLES_LEAF, seed=SEED):
        self.versao = VERSAO
        self.arvores = {
            parte: DecisionTreeClassifier(
                max_depth=max_depth, min_samples_leaf=min_samples_leaf, random_state=seed
            )
            for parte in PARTES
        }

    # --- API numérica (treino e scripts de avaliação) ---

    @staticmethod
    def entrada_da_parte(X, parte, escolhas):
        """Entrada da árvore da parte: o cenário + as características das peças anteriores."""
        colunas = [np.asarray(X, dtype=float)]
        for anterior in ANTERIORES[parte]:
            colunas.append(np.array([_atributos(str(nome)) for nome in escolhas[anterior]], dtype=float))
        return np.hstack(colunas)

    def fit(self, X, y_por_parte):
        """X: matriz de entradas; y_por_parte: {"cima": [...nomes...], "baixo": [...], "casaco": [...]}

        Cada árvore da cadeia treina com as peças CERTAS das anteriores (o look do gabarito).
        """
        for parte, arvore in self.arvores.items():
            arvore.fit(self.entrada_da_parte(X, parte, y_por_parte), y_por_parte[parte])
        return self

    def _prever(self, X):
        """Escolhe parte por parte, passando cada escolha para a próxima árvore.

        Retorna ({parte: nomes}, {parte: confiança}) já respeitando o catálogo de cada cenário.
        """
        X = np.asarray(X, dtype=float)
        cenarios = [_cenario_da_linha(linha) for linha in X]
        validas = [_validas(c.faixa_clima, c.genero, c.estilo) for c in cenarios]
        escolhas, confiancas = {}, {}
        for parte, arvore in self.arvores.items():
            proba = arvore.predict_proba(self.entrada_da_parte(X, parte, escolhas))
            permitidas = np.array([[peca_valida(v, parte, str(c)) for c in arvore.classes_] for v in validas])
            proba = np.where(permitidas, proba, 0.0)
            indices = proba.argmax(axis=1)
            nomes = arvore.classes_[indices].astype(object)
            confianca = proba[np.arange(len(X)), indices]
            # Folha que não conhece nenhuma peça permitida aqui: as regras do estilista decidem.
            for i in np.flatnonzero(confianca <= 0):
                nomes[i] = melhor_look(cenarios[i]).peca(parte)
            escolhas[parte], confiancas[parte] = nomes, confianca
        return escolhas, confiancas

    def predict(self, X):
        """Retorna {"cima": array de nomes, "baixo": ..., "casaco": ...}"""
        return self._prever(X)[0]

    def confianca(self, X):
        """Percentual dos exemplos de treino, na folha alcançada, que tinham a peça escolhida."""
        return self._prever(X)[1]

    # --- Porta Estilista (domínio) ---

    def prever(self, cenario: Cenario) -> Look:
        previsao = self.predict(_entrada(cenario))
        casaco = str(previsao["casaco"][0])
        return Look(
            cima=str(previsao["cima"][0]),
            baixo=str(previsao["baixo"][0]),
            casaco=None if casaco == NADA else casaco,
        )

    def explicar(self, cenario: Cenario) -> dict[str, list[str]]:
        """Caminho da decisão: as perguntas que cada árvore fez para este cenário.

        Retorna {"cima": ["estilo é Formal", "temperatura > 21.5", ...],
                 "baixo": [..., "parte de cima com formalidade > 3.5"], ...}
        """
        entrada = _entrada(cenario)
        escolhas = self.predict(entrada)
        caminhos = {}
        for parte, arvore in self.arvores.items():
            linha = self.entrada_da_parte(entrada, parte, escolhas)
            estrutura = arvore.tree_
            nos = arvore.decision_path(linha).indices
            nomes_colunas = FEATURES_POR_PARTE[parte]
            passos = []
            for no in nos[:-1]:  # o último nó é a folha (a resposta)
                coluna = nomes_colunas[estrutura.feature[no]]
                limite = estrutura.threshold[no]
                vai_para_esquerda = linha[0, estrutura.feature[no]] <= limite
                passos.append(_descrever_pergunta(coluna, limite, vai_para_esquerda))
            caminhos[parte] = passos
        return caminhos


_NOME_DA_PARTE = {"cima": "parte de cima", "baixo": "parte de baixo"}


def _descrever_pergunta(coluna, limite, resposta_sim):
    """Traduz 'estilo_Formal <= 0.5' em texto legível ('estilo NÃO é Formal')."""
    if coluna == "temperatura":
        return f"temperatura <= {limite:.1f}°C" if resposta_sim else f"temperatura > {limite:.1f}°C"
    tipo, valor = coluna.split("_", 1)
    if tipo in _NOME_DA_PARTE:  # característica de uma peça já escolhida (cadeia)
        quem = _NOME_DA_PARTE[tipo]
        if valor == "jeans":
            return f"{quem} NÃO é jeans" if resposta_sim else f"{quem} é jeans"
        return f"{quem} com {valor} <= {limite:.1f}" if resposta_sim else f"{quem} com {valor} > {limite:.1f}"
    # colunas one-hot: "<= 0.5" significa que a opção NÃO foi escolhida
    return f"{tipo} NÃO é {valor}" if resposta_sim else f"{tipo} é {valor}"
