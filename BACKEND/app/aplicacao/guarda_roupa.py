"""Casos de uso do guarda-roupa: cadastrar e listar peças do usuário."""
from app.dominio.guarda_roupa import RepositorioRoupas


class CadastrarRoupa:
    def __init__(self, roupas: RepositorioRoupas):
        self.roupas = roupas

    def executar(self, name: str | None, image_path: str | None, tags: list[str]) -> dict:
        return self.roupas.adicionar(name, image_path, tags).como_dict()


class ListarRoupas:
    def __init__(self, roupas: RepositorioRoupas):
        self.roupas = roupas

    def executar(self) -> list[dict]:
        return [r.como_dict() for r in self.roupas.listar()]
