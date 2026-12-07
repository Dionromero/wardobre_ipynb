"""Casos de uso dos votos 👍/👎: registrar (e disparar o retreino) e resumir."""
from typing import Protocol

from app.dominio.feedback import RepositorioVotos, Voto, resumo
from app.dominio.vestuario import Cenario


class AgendadorRetreino(Protocol):
    def agendar(self) -> None: ...


class RegistrarVoto:
    def __init__(self, votos: RepositorioVotos, retreino: AgendadorRetreino):
        self.votos = votos
        self.retreino = retreino

    def executar(self, temperatura: float, genero: str, estilo: str, look: dict, valor: int) -> dict:
        """Levanta CenarioInvalido / VotoInvalido se o voto não puder virar dado de treino."""
        voto = Voto.registrar(Cenario(temperatura, genero, estilo), look, valor)
        self.votos.salvar(voto)
        self.retreino.agendar()
        return resumo(self.votos.listar())


class ResumirVotos:
    def __init__(self, votos: RepositorioVotos):
        self.votos = votos

    def executar(self) -> dict:
        return resumo(self.votos.listar())
