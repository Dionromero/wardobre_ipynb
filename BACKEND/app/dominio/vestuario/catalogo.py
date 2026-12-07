"""Catálogo de peças: a fonte da verdade sobre o que pode ser usado em cada cenário.

Cada peça diz:
  - parte:   cima, baixo, casaco ou corpo_inteiro
  - generos: U (unissex), F (feminino) ou M (masculino)
  - climas:  faixas de clima em que a peça serve (ver FaixaClima)
  - estilos: estilos em que a peça combina

Regra de ouro (verificada por cobertura_catalogo()): para TODO estilo, gênero e clima
existe pelo menos uma peça de cima, uma de baixo e, no frio, um casaco.

Gênero: TODAS as peças são "U" (unissex). O catálogo não restringe roupa por gênero;
se um grupo prefere certas peças, o modelo aprende isso pelos votos dos usuários
(dominio/feedback), e não por uma regra fixa escrita pela equipe.
O campo continua existindo ("F"/"M") caso alguma peça precise de restrição no futuro.

O catálogo também é o LIMITE do modelo: o treino só usa peças válidas e um voto
nunca faz o modelo sugerir uma peça fora daqui.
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

    def __post_init__(self) -> None:
        # Aceita listas na declaração do catálogo, mas guarda tuplas (imutável).
        for campo in ("generos", "climas", "estilos"):
            object.__setattr__(self, campo, tuple(getattr(self, campo)))

    @property
    def unissex(self) -> bool:
        return self.generos == ("U",)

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


_PECAS = [
    # ---------------- CIMA ----------------
    Peca("Camiseta Básica",    "cima", ["U"], [Q, N], ["Casual", "Minimalista", "Verao", "Inverno", "Boho", "Workwear"]),
    Peca("Camiseta Oversized", "cima", ["U"], [Q, N, F, MF], ["Streetwear", "Grunge", "Y2K"]),
    Peca("Camiseta Dry",       "cima", ["U"], [Q, N, F, MF], ["Esportivo"]),
    Peca("Regata Sport",       "cima", ["U"], [Q], ["Esportivo", "Verao"]),
    Peca("Camisa Social",      "cima", ["U"], [Q, N, F, MF], ["Formal", "Glam"]),
    Peca("Suéter",             "cima", ["U"], [F, MF], ["Casual", "Inverno", "Minimalista", "Preppy", "Vintage", "Verao", "Boho"]),
    Peca("Top Cropped",        "cima", ["U"], [Q, N], ["Y2K", "Streetwear"]),
    Peca("Blusa de Seda",      "cima", ["U"], [Q, N], ["Glam", "Formal", "Minimalista"]),
    Peca("Camisa Polo",        "cima", ["U"], [Q, N], ["Preppy", "Casual", "Vintage"]),
    Peca("Camisa Jeans",       "cima", ["U"], [N, F], ["Workwear", "Vintage", "Casual", "Boho", "Verao"]),
    Peca("Bata Estampada",     "cima", ["U"], [Q, N], ["Boho", "Verao"]),
    Peca("Camisa Xadrez",      "cima", ["U"], [N, F, MF], ["Grunge", "Workwear", "Vintage", "Inverno"]),
    Peca("Top de Brilho",      "cima", ["U"], [Q, N], ["Glam", "Y2K"]),

    # ---------------- BAIXO ----------------
    Peca("Jeans Reto",      "baixo", ["U"], [N, F, MF], ["Casual", "Minimalista", "Inverno", "Verao", "Vintage", "Boho", "Preppy"]),
    Peca("Jeans Rasgado",   "baixo", ["U"], [Q, N, F], ["Grunge", "Streetwear", "Y2K", "Casual"]),
    Peca("Calça Cargo",     "baixo", ["U"], [N, F, MF], ["Streetwear", "Workwear", "Y2K"]),
    Peca("Calça Social",    "baixo", ["U"], [N, F, MF], ["Formal"]),
    Peca("Legging",         "baixo", ["U"], [Q, N, F, MF], ["Esportivo"]),
    Peca("Short Esportivo", "baixo", ["U"], [Q], ["Esportivo"]),
    Peca("Saia Mídi",       "baixo", ["U"], [Q, N], ["Formal", "Vintage", "Minimalista"]),
    Peca("Saia Plissada",   "baixo", ["U"], [Q, N], ["Preppy", "Y2K"]),
    Peca("Calça Jogger",    "baixo", ["U"], [N, F, MF], ["Esportivo", "Streetwear", "Casual"]),
    Peca("Short Jeans",     "baixo", ["U"], [Q], ["Casual", "Verao", "Grunge"]),
    Peca("Calça de Couro",  "baixo", ["U"], [F, MF], ["Grunge", "Glam"]),
    Peca("Calça Wide Leg",  "baixo", ["U"], [Q, N, F], ["Minimalista", "Glam", "Boho", "Verao"]),
    Peca("Saia Longa",      "baixo", ["U"], [Q, N], ["Boho", "Verao"]),
    Peca("Minissaia",       "baixo", ["U"], [Q, N], ["Y2K", "Glam", "Grunge"]),
    Peca("Bermuda",         "baixo", ["U"], [Q], ["Verao", "Casual", "Workwear", "Preppy", "Streetwear", "Boho"]),
    Peca("Calça Chino",     "baixo", ["U"], [Q, N, F], ["Preppy", "Formal", "Minimalista", "Workwear", "Vintage", "Inverno"]),
    Peca("Calça Grossa",    "baixo", ["U"], [MF], ["Inverno", "Workwear", "Casual"]),

    # ---------------- CASACO (no calor "Q" a resposta esperada é "Nada") ----------------
    Peca("Moletom Hoodie",     "casaco", ["U"], [N, F, MF], ["Casual", "Streetwear", "Grunge", "Verao"]),
    Peca("Jaqueta Jeans",      "casaco", ["U"], [N, F], ["Casual", "Vintage", "Boho", "Y2K", "Grunge"]),
    Peca("Blazer",             "casaco", ["U"], [N, F], ["Formal", "Preppy", "Minimalista", "Glam"]),
    Peca("Jaqueta Sport",      "casaco", ["U"], [N, F, MF], ["Esportivo"]),
    Peca("Sobretudo",          "casaco", ["U"], [MF], ["Formal", "Minimalista", "Inverno", "Preppy"]),
    Peca("Cardigan",           "casaco", ["U"], [N, F], ["Vintage", "Boho", "Preppy", "Minimalista", "Inverno"]),
    Peca("Jaqueta Bomber",     "casaco", ["U"], [N, F], ["Streetwear", "Y2K", "Casual"]),
    Peca("Jaqueta de Couro",   "casaco", ["U"], [F, MF], ["Grunge", "Glam", "Y2K"]),
    Peca("Jaqueta Curta",      "casaco", ["U"], [N], ["Verao", "Y2K", "Glam"]),
    Peca("Jaqueta Utilitária", "casaco", ["U"], [N, F, MF], ["Workwear"]),
    Peca("Jaqueta de Pelo",    "casaco", ["U"], [MF], ["Inverno", "Glam", "Boho", "Casual"]),
    Peca("Trench Coat",        "casaco", ["U"], [F, MF], ["Vintage", "Minimalista", "Inverno"]),

    # ---------------- CORPO INTEIRO (fora do modelo: não há saída para eles) ----------------
    Peca("Vestido Casual", "corpo_inteiro", ["U"], [Q, N], ["Casual"]),
    Peca("Terno",          "corpo_inteiro", ["U"], [N, F], ["Formal"]),
    Peca("Vestido Social", "corpo_inteiro", ["U"], [Q, N], ["Formal"]),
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
