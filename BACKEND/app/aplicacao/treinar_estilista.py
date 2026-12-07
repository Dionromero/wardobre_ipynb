"""Caso de uso: (re)treinar o estilista com o catálogo + votos dos usuários."""
from dataclasses import dataclass, field
from typing import Protocol

from app.dominio.feedback import RepositorioVotos, saldo_por_peca
from app.dominio.recomendacao.portas import Estilista


class Treinador(Protocol):
    def treinar(self, preferencias: dict) -> Estilista: ...

    def validar(self, modelo: Estilista) -> tuple[float, list[dict]]: ...


class RepositorioModelo(Protocol):
    def salvar(self, modelo: Estilista) -> None: ...


@dataclass
class RelatorioTreino:
    modelo: Estilista
    votos_usados: int
    taxa_looks_validos: float
    falhas: list[dict] = field(default_factory=list)


class TreinarEstilista:
    def __init__(self, votos: RepositorioVotos, treinador: Treinador, repositorio_modelo: RepositorioModelo,
                 usar_votos: bool = True):
        self.votos = votos
        self.treinador = treinador
        self.repositorio_modelo = repositorio_modelo
        self.usar_votos = usar_votos

    def executar(self) -> RelatorioTreino:
        votos = self.votos.listar() if self.usar_votos else []
        modelo = self.treinador.treinar(saldo_por_peca(votos))
        taxa, falhas = self.treinador.validar(modelo)
        self.repositorio_modelo.salvar(modelo)
        return RelatorioTreino(modelo, len(votos), taxa, falhas)
