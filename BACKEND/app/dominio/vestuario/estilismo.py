"""Regras de estilismo: quão bom é um look para um cenário.

O catálogo diz o que PODE ser usado. Estas regras dizem o que é MELHOR entre as opções
válidas, e são elas que montam o gabarito do treino das árvores:

  - Tecido certo para o clima: cada peça tem um aquecimento (1 = fresca, 5 = muito quente)
    e cada temperatura pede um nível. Quanto mais perto, melhor: linho no calor, lã no frio.
  - Formalidade do estilo: cada estilo pede um nível (Esportivo 1 ... Formal 5).
  - Coerência do look: peças de formalidades muito diferentes não combinam (camisa social
    com bermuda), e jeans com jeans com jeans pesa a mão.
  - Unissex: quem escolhe "unissex" recebe de preferência peças sem gênero.
  - Votos: cada 👍/👎 soma ou tira pontos da peça naquele cenário (estilo, gênero e clima).

A pontuação de um look é a soma de uma parte por peça (pontuacao_peca) e de uma parte do
conjunto (pontuacao_conjunto). O treino usa essas mesmas duas funções.
"""
from collections.abc import Iterable
from itertools import product

from app.dominio.vestuario.catalogo import CATALOGO, Peca, pecas_validas
from app.dominio.vestuario.cenario import Cenario
from app.dominio.vestuario.look import Look

FORMALIDADE_DO_ESTILO = {
    "Esportivo": 1, "Streetwear": 1, "Grunge": 1,
    "Casual": 2, "Boho": 2, "Verao": 2, "Inverno": 2, "Workwear": 2, "Y2K": 2,
    "Minimalista": 3, "Vintage": 3,
    "Preppy": 4, "Glam": 4,
    "Formal": 5,
}

PESO_CALOR = 1.0       # por ponto de distância entre o aquecimento da peça e o ideal
PESO_ESTILO = 0.6      # por ponto de distância entre a formalidade média do look e a do estilo
PESO_COERENCIA = 0.5   # por ponto de diferença de formalidade entre as peças, além de 1
PENALIDADE_JEANS = {2: 0.6, 3: 2.0}  # duas ou três peças jeans no mesmo look
PENALIDADE_PECA_COM_GENERO = 0.75    # para quem escolheu "unissex"
PESO_VOTO = 0.5        # pontos por voto de saldo (👍 - 👎) da peça no cenário


def _limitar(valor: float, minimo: float = 1.0, maximo: float = 5.0) -> float:
    return min(maximo, max(minimo, valor))


def aquecimento_ideal(temperatura: float, parte: str) -> float:
    """Aquecimento que a temperatura pede para a parte do look (1 a 5).

    Cima e baixo: 1 a partir de 28 °C, 5 abaixo de 0 °C (um ponto a cada 7 °C).
    Casaco: 1 aos 21 °C (algo leve no ameno), 5 abaixo de −1 °C (um ponto a cada 5,5 °C).
    """
    if parte == "casaco":
        return _limitar(1 + (21 - temperatura) / 5.5)
    return _limitar(1 + (28 - temperatura) / 7)


def pontuacao_peca(cenario: Cenario, peca: Peca, preferencias: dict | None = None) -> float:
    """Parte da pontuação que depende só da peça: calor certo, gênero (unissex) e votos."""
    pontos = -PESO_CALOR * abs(peca.aquecimento - aquecimento_ideal(cenario.temperatura, peca.parte))
    if cenario.genero == "unisex" and not peca.unissex:
        pontos -= PENALIDADE_PECA_COM_GENERO
    if preferencias:
        chave = (cenario.estilo, cenario.genero, cenario.faixa_clima.value, peca.parte, peca.nome)
        pontos += PESO_VOTO * preferencias.get(chave, 0)
    return pontos


def pontuacao_conjunto(estilo: str, pecas: Iterable[Peca]) -> float:
    """Parte da pontuação que depende do look inteiro: formalidade do estilo e coerência."""
    pecas = list(pecas)
    formalidades = [p.formalidade for p in pecas]
    media = sum(formalidades) / len(formalidades)
    pontos = -PESO_ESTILO * abs(media - FORMALIDADE_DO_ESTILO[estilo])
    pontos -= PESO_COERENCIA * max(0, max(formalidades) - min(formalidades) - 1)
    pontos -= PENALIDADE_JEANS.get(sum(p.jeans for p in pecas), 0.0)
    return pontos


def pecas_do_look(look: Look) -> list[Peca]:
    return [CATALOGO[nome] for nome in (look.cima, look.baixo, look.casaco) if nome]


def pontuar_look(cenario: Cenario, look: Look, preferencias: dict | None = None) -> float:
    pecas = pecas_do_look(look)
    return sum(pontuacao_peca(cenario, p, preferencias) for p in pecas) + pontuacao_conjunto(cenario.estilo, pecas)


def looks_possiveis(cenario: Cenario) -> list[Look]:
    """Todas as combinações de peças válidas no cenário (sem casaco quando não há nenhum)."""
    validas = pecas_validas(cenario)
    casacos = validas["casaco"] or [None]
    return [Look(c, b, k) for c, b, k in product(validas["cima"], validas["baixo"], casacos)]


def melhor_look(cenario: Cenario, preferencias: dict | None = None) -> Look:
    """O look de maior pontuação entre os válidos (o que o estilista "ideal" escolheria)."""
    return max(looks_possiveis(cenario), key=lambda look: pontuar_look(cenario, look, preferencias))
