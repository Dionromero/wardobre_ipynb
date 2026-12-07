from typing import Protocol

from app.dominio.feedback.voto import Voto


class RepositorioVotos(Protocol):
    def salvar(self, voto: Voto) -> None: ...

    def listar(self) -> list[Voto]: ...
