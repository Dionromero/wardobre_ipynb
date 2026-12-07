"""O look recomendado: uma peça de cima, uma de baixo e, se fizer sentido, um casaco."""
from dataclasses import dataclass

from app.dominio.vestuario.catalogo import NADA


@dataclass(frozen=True)
class Look:
    cima: str
    baixo: str
    casaco: str | None = None  # None = sem terceira peça

    def peca(self, parte: str) -> str:
        """Nome da peça na parte pedida, usando "Nada" para a ausência de casaco."""
        valor = getattr(self, parte)
        return valor if valor else NADA

    def como_dict(self) -> dict:
        return {"cima": self.cima, "baixo": self.baixo, "casaco": self.casaco}
