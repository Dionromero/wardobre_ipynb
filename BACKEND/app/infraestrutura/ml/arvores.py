"""Modelo de recomendação: três Árvores de Decisão (scikit-learn), uma para cada parte do look.

Como funciona, em resumo:
  - Entrada (features): temperatura + gênero + estilo.
  - Cada árvore aprende perguntas do tipo "temperatura <= 14.5?" ou "estilo é Formal?"
    e, no fim do caminho (folha), responde qual peça usar.
  - Diferente de uma rede neural, dá para LER as regras aprendidas (ver scripts/visualizar_arvore.py).
"""
import numpy as np
from sklearn.tree import DecisionTreeClassifier

ROUPAS_CIMA = [
    "Camiseta Básica", "Camiseta Oversized", "Camiseta Dry", "Regata Sport",
    "Camisa Social", "Suéter", "Top Cropped", "Blusa de Seda", "Camisa Polo",
    "Camisa Jeans", "Bata Estampada", "Camisa Xadrez", "Top de Brilho"
]

ROUPAS_BAIXO = [
    "Jeans Reto", "Jeans Rasgado", "Calça Cargo", "Calça Social", "Legging",
    "Short Esportivo", "Saia Mídi", "Saia Plissada", "Calça Jogger",
    "Short Jeans", "Calça de Couro", "Calça Wide Leg", "Saia Longa",
    "Minissaia", "Bermuda", "Calça Chino", "Calça Grossa"
]

ROUPAS_CASACO = [
    "Nada", "Moletom Hoodie", "Jaqueta Jeans", "Blazer", "Jaqueta Sport",
    "Sobretudo", "Cardigan", "Jaqueta Bomber", "Jaqueta de Couro",
    "Jaqueta Curta", "Jaqueta Utilitária", "Jaqueta de Pelo", "Trench Coat"
]

ESTILOS = ["Casual", "Formal", "Esportivo", "Inverno", "Verao", "Streetwear", "Minimalista", "Vintage", "Y2K", "Boho", "Grunge", "Preppy", "Glam", "Workwear"]
GENEROS = ["male", "female", "unisex"]

# Uma árvore para cada parte do look, com o catálogo de peças possíveis.
PARTES = {"cima": ROUPAS_CIMA, "baixo": ROUPAS_BAIXO, "casaco": ROUPAS_CASACO}

# Nome de cada coluna da entrada (aparece nas regras da árvore).
FEATURES = ["temperatura"] + [f"genero_{g}" for g in GENEROS] + [f"estilo_{e}" for e in ESTILOS]

# Hiperparâmetros da árvore
MAX_DEPTH = None       # sem limite fixo de perguntas: quem controla o tamanho é o MIN_SAMPLES_LEAF
MIN_SAMPLES_LEAF = 50  # cada folha precisa de pelo menos 50 exemplos (evita decorar o sorteio do gabarito)
SEED = 42


def preparar_dados_entrada(temp, genero, estilo):
    """Transforma (temperatura, gênero, estilo) em uma linha numérica.

    - Temperatura entra como está: árvores não precisam de normalização.
    - Gênero e estilo viram "one-hot": uma coluna 0/1 para cada opção.
    """
    g_vec = [1 if genero == g else 0 for g in GENEROS]
    s_vec = [1 if estilo == e else 0 for e in ESTILOS]
    return np.array([[float(temp)] + g_vec + s_vec], dtype=float)


class Estilista:
    """Agrupa as três árvores de decisão (cima, baixo e casaco)."""

    def __init__(self, max_depth=MAX_DEPTH, min_samples_leaf=MIN_SAMPLES_LEAF, seed=SEED):
        self.arvores = {
            parte: DecisionTreeClassifier(
                max_depth=max_depth, min_samples_leaf=min_samples_leaf, random_state=seed
            )
            for parte in PARTES
        }

    def fit(self, X, y_por_parte):
        """X: matriz de entradas; y_por_parte: {"cima": [...nomes...], "baixo": [...], "casaco": [...]}"""
        for parte, arvore in self.arvores.items():
            arvore.fit(X, y_por_parte[parte])
        return self

    def predict(self, X):
        """Retorna {"cima": array de nomes, "baixo": ..., "casaco": ...}"""
        return {parte: arvore.predict(X) for parte, arvore in self.arvores.items()}

    def confianca(self, X):
        """Percentual dos exemplos de treino, na folha alcançada, que tinham a peça prevista."""
        return {parte: arvore.predict_proba(X).max(axis=1) for parte, arvore in self.arvores.items()}

    def explicar(self, temp, genero, estilo):
        """Caminho da decisão: as perguntas que cada árvore fez para este cenário.

        Retorna {"cima": ["estilo é Formal", "temperatura > 21.5", ...], ...}
        """
        entrada = preparar_dados_entrada(temp, genero, estilo)
        caminhos = {}
        for parte, arvore in self.arvores.items():
            estrutura = arvore.tree_
            nos = arvore.decision_path(entrada).indices
            passos = []
            for no in nos[:-1]:  # o último nó é a folha (a resposta)
                coluna = FEATURES[estrutura.feature[no]]
                limite = estrutura.threshold[no]
                vai_para_esquerda = entrada[0, estrutura.feature[no]] <= limite
                passos.append(_descrever_pergunta(coluna, limite, vai_para_esquerda))
            caminhos[parte] = passos
        return caminhos


def _descrever_pergunta(coluna, limite, resposta_sim):
    """Traduz 'estilo_Formal <= 0.5' em texto legível ('estilo NÃO é Formal')."""
    if coluna == "temperatura":
        return f"temperatura <= {limite:.1f}°C" if resposta_sim else f"temperatura > {limite:.1f}°C"
    tipo, valor = coluna.split("_", 1)
    # colunas one-hot: "<= 0.5" significa que a opção NÃO foi escolhida
    return f"{tipo} NÃO é {valor}" if resposta_sim else f"{tipo} é {valor}"
