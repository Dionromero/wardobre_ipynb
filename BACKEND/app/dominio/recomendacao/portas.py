"""Portas da recomendação: o que o domínio precisa do mundo externo, sem saber como é feito.

A infraestrutura implementa cada porta (ex.: o Estilista com árvores do scikit-learn,
o clima com a OpenWeatherMap). Nos testes, qualquer objeto com os mesmos métodos serve.
"""
from typing import Protocol

from app.dominio.vestuario import Cenario, Look


class Estilista(Protocol):
    """O modelo de IA que escolhe o look."""

    def prever(self, cenario: Cenario) -> Look: ...

    def explicar(self, cenario: Cenario) -> dict[str, list[str]]:
        """Perguntas que o modelo fez até escolher cada peça: {"cima": [...], ...}."""
        ...


class ProvedorClima(Protocol):
    @property
    def configurado(self) -> bool: ...

    def previsao(self, local: str | None = None) -> dict | None:
        """Clima atual + previsão por hora, ou None se indisponível."""
        ...


class ProvedorImagens(Protocol):
    def buscar(self, peca: str | None, genero: str, estilo: str | None = None) -> str | None:
        """URL (ou data: URI) com a foto da peça; None quando não há peça.

        O estilo ajuda a escolher entre fotos da mesma peça (a saia mídi lisa no Formal,
        a estampada no Vintage)."""
        ...

    def imagem_calcado(self) -> str: ...
