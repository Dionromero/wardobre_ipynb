"""Catálogo de peças: a fonte da verdade sobre o que pode ser usado em cada cenário.

Cada peça diz:
  - parte:       cima, baixo, casaco ou corpo_inteiro
  - generos:     U (unissex), F (feminino) ou M (masculino)
  - climas:      faixas de clima em que a peça serve (ver FaixaClima)
  - estilos:     estilos em que a peça combina
  - tecido:      material principal (linho, lã, jeans, couro...)
  - aquecimento: quanto a peça esquenta, de 1 (fresca, para o calor) a 5 (muito quente)
  - formalidade: de 1 (esportiva) a 5 (social)

Regra de ouro (verificada por cobertura_catalogo()): para TODO estilo, gênero e clima
existe pelo menos uma peça de cima, uma de baixo e, no frio, um casaco.

Gênero: saias, tops, blusas e a jaqueta curta são "F" e não aparecem no look masculino.
O resto é "U" e serve para todos. Quem escolhe "unissex" pode receber qualquer peça,
mas as regras de estilismo (estilismo.py) dão preferência às peças sem gênero.

O catálogo é o LIMITE do modelo: o treino só usa peças válidas, a previsão descarta
peças fora dele, e um voto nunca faz o modelo sugerir uma peça fora daqui.
Quem escolhe a MELHOR entre as válidas são as regras de estilismo (estilismo.py).
"""
from dataclasses import dataclass

from app.dominio.vestuario.cenario import ESTILOS, GENEROS, Cenario, FaixaClima

Q, N, F, MF = FaixaClima.QUENTE, FaixaClima.AMENO, FaixaClima.FRIO, FaixaClima.MUITO_FRIO

PARTES_DO_LOOK = ("cima", "baixo", "casaco")
NADA = "Nada"  # resposta do casaco quando não é preciso usar um


@dataclass(frozen=True)
class Peca:
    nome: str
    parte: str
    generos: tuple[str, ...]
    climas: tuple[FaixaClima, ...]
    estilos: tuple[str, ...]
    tecido: str
    aquecimento: int  # 1 = fresca ... 5 = muito quente
    formalidade: int  # 1 = esportiva ... 5 = social

    def __post_init__(self) -> None:
        # Aceita listas na declaração do catálogo, mas guarda tuplas (imutável).
        for campo in ("generos", "climas", "estilos"):
            object.__setattr__(self, campo, tuple(getattr(self, campo)))

    @property
    def unissex(self) -> bool:
        return self.generos == ("U",)

    @property
    def jeans(self) -> bool:
        return self.tecido == "jeans"

    def serve_para(self, cenario: Cenario) -> bool:
        if cenario.estilo not in self.estilos:
            return False
        if not any(g in _generos_permitidos(cenario.genero) for g in self.generos):
            return False
        clima = cenario.faixa_clima
        if clima in self.climas:
            return True
        # Peça de muito frio também serve no frio; peça de cima do calor também serve no ameno.
        if clima == F and MF in self.climas:
            return True
        return clima == N and Q in self.climas and self.parte == "cima"


U, FEM = ["U"], ["F"]

_PECAS = [
    # nome, parte, gêneros, climas, estilos, tecido, aquecimento, formalidade
    # ---------------- CIMA ----------------
    Peca("Camiseta Básica",    "cima", U,   [Q, N], ["Casual", "Minimalista", "Verao", "Inverno", "Boho", "Workwear"], "algodão", 1, 2),
    Peca("Camiseta Oversized", "cima", U,   [Q, N, F, MF], ["Streetwear", "Grunge", "Y2K"], "algodão", 1, 1),
    Peca("Camiseta Dry",       "cima", U,   [Q, N, F, MF], ["Esportivo"], "malha técnica", 1, 1),
    Peca("Regata Sport",       "cima", U,   [Q], ["Esportivo", "Verao"], "malha técnica", 1, 1),
    Peca("Camisa Social",      "cima", U,   [Q, N, F, MF], ["Formal", "Glam"], "tricoline", 2, 5),
    Peca("Suéter",             "cima", U,   [F, MF], ["Casual", "Inverno", "Minimalista", "Preppy", "Vintage", "Verao", "Boho"], "lã", 4, 3),
    Peca("Top Cropped",        "cima", FEM, [Q, N], ["Y2K", "Streetwear"], "malha", 1, 2),
    Peca("Blusa de Seda",      "cima", FEM, [Q, N], ["Glam", "Formal", "Minimalista"], "seda", 1, 4),
    Peca("Camisa Polo",        "cima", U,   [Q, N], ["Preppy", "Casual", "Vintage"], "piquê", 2, 3),
    Peca("Camisa Jeans",       "cima", U,   [N, F], ["Workwear", "Vintage", "Casual", "Boho", "Verao"], "jeans", 3, 2),
    Peca("Bata Estampada",     "cima", FEM, [Q, N], ["Boho", "Verao"], "viscose", 1, 2),
    Peca("Camisa Xadrez",      "cima", U,   [N, F, MF], ["Grunge", "Workwear", "Vintage", "Inverno"], "flanela", 3, 2),
    Peca("Top de Brilho",      "cima", FEM, [Q, N], ["Glam", "Y2K"], "paetê", 1, 4),
    Peca("Camisa de Linho",    "cima", U,   [Q, N], ["Verao", "Boho", "Minimalista", "Casual", "Preppy"], "linho", 1, 3),

    # ---------------- BAIXO ----------------
    Peca("Jeans Reto",      "baixo", U,   [N, F, MF], ["Casual", "Minimalista", "Inverno", "Verao", "Vintage", "Boho", "Preppy"], "jeans", 3, 2),
    Peca("Jeans Rasgado",   "baixo", U,   [Q, N, F], ["Grunge", "Streetwear", "Y2K", "Casual"], "jeans", 2, 1),
    Peca("Calça Cargo",     "baixo", U,   [N, F, MF], ["Streetwear", "Workwear", "Y2K"], "sarja", 3, 1),
    Peca("Calça Social",    "baixo", U,   [N, F, MF], ["Formal"], "alfaiataria", 3, 5),
    Peca("Legging",         "baixo", FEM, [Q, N, F, MF], ["Esportivo"], "malha técnica", 2, 1),
    Peca("Short Esportivo", "baixo", U,   [Q], ["Esportivo"], "malha técnica", 1, 1),
    Peca("Saia Mídi",       "baixo", FEM, [Q, N], ["Formal", "Vintage", "Minimalista"], "crepe", 2, 4),
    Peca("Saia Plissada",   "baixo", FEM, [Q, N], ["Preppy", "Y2K"], "poliéster", 2, 3),
    Peca("Calça Jogger",    "baixo", U,   [N, F, MF], ["Esportivo", "Streetwear", "Casual"], "moletom", 3, 1),
    Peca("Short Jeans",     "baixo", U,   [Q], ["Casual", "Verao", "Grunge"], "jeans", 1, 1),
    Peca("Calça de Couro",  "baixo", U,   [F, MF], ["Grunge", "Glam"], "couro", 4, 3),
    Peca("Calça Wide Leg",  "baixo", U,   [Q, N, F], ["Minimalista", "Glam", "Boho", "Verao"], "viscose", 2, 3),
    Peca("Saia Longa",      "baixo", FEM, [Q, N], ["Boho", "Verao"], "viscose", 1, 2),
    Peca("Minissaia",       "baixo", FEM, [Q, N], ["Y2K", "Glam", "Grunge"], "sarja", 1, 2),
    Peca("Bermuda",         "baixo", U,   [Q], ["Verao", "Casual", "Workwear", "Preppy", "Streetwear", "Boho"], "sarja", 1, 1),
    Peca("Calça Chino",     "baixo", U,   [Q, N, F], ["Preppy", "Formal", "Minimalista", "Workwear", "Vintage", "Inverno"], "sarja", 2, 3),
    Peca("Calça Grossa",    "baixo", U,   [MF], ["Inverno", "Workwear", "Casual"], "lã", 5, 2),
    Peca("Calça de Linho",  "baixo", U,   [Q, N], ["Verao", "Boho", "Minimalista", "Formal", "Casual"], "linho", 1, 3),

    # ---------------- CASACO (no calor "Q" a resposta esperada é "Nada") ----------------
    Peca("Moletom Hoodie",     "casaco", U,   [N, F, MF], ["Casual", "Streetwear", "Grunge", "Verao", "Esportivo"], "moletom", 3, 1),
    Peca("Jaqueta Jeans",      "casaco", U,   [N, F], ["Casual", "Vintage", "Boho", "Y2K", "Grunge"], "jeans", 2, 2),
    Peca("Blazer",             "casaco", U,   [N, F], ["Formal", "Preppy", "Minimalista", "Glam"], "alfaiataria", 2, 5),
    Peca("Jaqueta Sport",      "casaco", U,   [N, F, MF], ["Esportivo"], "nylon", 2, 1),
    Peca("Sobretudo",          "casaco", U,   [MF], ["Formal", "Minimalista", "Inverno", "Preppy"], "lã", 5, 5),
    Peca("Cardigan",           "casaco", U,   [N, F], ["Vintage", "Boho", "Preppy", "Minimalista", "Inverno"], "tricô", 2, 3),
    Peca("Jaqueta Bomber",     "casaco", U,   [N, F], ["Streetwear", "Y2K", "Casual"], "nylon", 3, 2),
    Peca("Jaqueta de Couro",   "casaco", U,   [F, MF], ["Grunge", "Glam", "Y2K"], "couro", 3, 3),
    Peca("Jaqueta Curta",      "casaco", FEM, [N], ["Verao", "Y2K", "Glam"], "tweed", 1, 3),
    Peca("Jaqueta Utilitária", "casaco", U,   [N, F, MF], ["Workwear"], "sarja", 3, 2),
    Peca("Jaqueta de Pelo",    "casaco", U,   [MF], ["Inverno", "Glam", "Boho", "Casual"], "pelo sintético", 5, 3),
    Peca("Trench Coat",        "casaco", U,   [F, MF], ["Vintage", "Minimalista", "Inverno"], "gabardine", 3, 4),
    Peca("Jaqueta Puffer",     "casaco", U,   [F, MF], ["Streetwear", "Casual", "Esportivo", "Inverno", "Workwear"], "nylon acolchoado", 5, 1),

    # ---------------- CORPO INTEIRO (fora do modelo: não há saída para eles) ----------------
    Peca("Vestido Casual", "corpo_inteiro", FEM, [Q, N], ["Casual"], "algodão", 1, 2),
    Peca("Terno",          "corpo_inteiro", U,   [N, F], ["Formal"], "alfaiataria", 3, 5),
    Peca("Vestido Social", "corpo_inteiro", FEM, [Q, N], ["Formal"], "crepe", 2, 5),
]


CATALOGO: dict[str, Peca] = {p.nome: p for p in _PECAS}

# Peças que o modelo pode responder em cada parte do look (o casaco aceita também "Nada").
PECAS_POR_PARTE: dict[str, list[str]] = {
    "cima": [p.nome for p in _PECAS if p.parte == "cima"],
    "baixo": [p.nome for p in _PECAS if p.parte == "baixo"],
    "casaco": [NADA] + [p.nome for p in _PECAS if p.parte == "casaco"],
}


def _generos_permitidos(genero_usuario: str) -> tuple[str, ...]:
    if genero_usuario == "male":
        return ("M", "U")
    if genero_usuario == "female":
        return ("F", "U")
    return ("M", "F", "U")


def pecas_validas(cenario: Cenario) -> dict[str, list[str]]:
    """Peças do catálogo que servem no cenário, separadas por parte (inclui corpo_inteiro)."""
    validas: dict[str, list[str]] = {"cima": [], "baixo": [], "casaco": [], "corpo_inteiro": []}
    for peca in _PECAS:
        if peca.serve_para(cenario):
            validas[peca.parte].append(peca.nome)
    return validas


def peca_valida(validas: dict[str, list[str]], parte: str, peca: str) -> bool:
    """A peça está entre as válidas? "Nada" só é válido quando não existe nenhuma opção."""
    return peca in validas[parte] or (peca == NADA and not validas[parte])


# Temperatura representativa de cada faixa, usada na verificação de cobertura.
_TEMP_EXEMPLO = {Q: 30, N: 18, F: 12, MF: 0}


def cobertura_catalogo(estilos=ESTILOS, generos=GENEROS) -> list[tuple[str, str, str, str]]:
    """Lista os buracos do catálogo: (estilo, gênero, clima, parte) sem nenhuma peça válida."""
    buracos = []
    for est in estilos:
        for gen in generos:
            for clima, temp in _TEMP_EXEMPLO.items():
                validas = pecas_validas(Cenario(temp, gen, est))
                partes = ["cima", "baixo"] + (["casaco"] if clima in (F, MF) else [])
                buracos += [(est, gen, clima.value, p) for p in partes if not validas[p]]
    return buracos
