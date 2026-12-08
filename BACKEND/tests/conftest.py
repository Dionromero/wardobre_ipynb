"""Fixtures compartilhadas: dublês das portas (sem rede, sem disco) e um modelo treinado uma vez."""
import pytest

from app.dominio.vestuario import Cenario, Look


class EstilistaFalso:
    """Sempre o mesmo look; registra os cenários recebidos."""

    def __init__(self, look=Look("Camiseta Básica", "Jeans Reto", None)):
        self.look = look
        self.cenarios: list[Cenario] = []

    def prever(self, cenario):
        self.cenarios.append(cenario)
        return self.look

    def explicar(self, cenario):
        return {"cima": ["temperatura > 20.0°C"], "baixo": [], "casaco": []}


class ClimaFalso:
    def __init__(self, temperatura=None, configurado=True):
        self.temperatura = temperatura
        self.configurado = configurado

    def previsao(self, local=None):
        if self.temperatura is None:
            return None
        return {"location": {"name": local}, "current": {"temp_c": self.temperatura}}


class ImagensFalsas:
    def __init__(self):
        self.estilos = []

    def buscar(self, peca, genero, estilo=None):
        self.estilos.append(estilo)
        return f"img://{peca}" if peca else None

    def imagem_calcado(self):
        return "img://pes"


class VotosEmMemoria:
    def __init__(self):
        self.votos = []

    def salvar(self, voto):
        self.votos.append(voto)

    def listar(self):
        return list(self.votos)


class RetreinoEspiao:
    def __init__(self):
        self.chamadas = 0

    def agendar(self):
        self.chamadas += 1


@pytest.fixture(scope="session")
def modelo_treinado():
    """Árvores treinadas só com o catálogo (seed fixa). Treina uma vez por sessão (~2 s)."""
    from app.infraestrutura.ml.treino import TreinadorArvores

    return TreinadorArvores().treinar(preferencias={})
