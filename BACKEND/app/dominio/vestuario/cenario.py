"""Cenário de uma recomendação (temperatura + gênero + estilo) e faixas de clima."""
import math
from dataclasses import dataclass
from enum import StrEnum

from app.dominio.erros import CenarioInvalido

GENEROS = ("male", "female", "unisex")
ESTILOS = (
    "Casual", "Formal", "Esportivo", "Inverno", "Verao", "Streetwear", "Minimalista",
    "Vintage", "Y2K", "Boho", "Grunge", "Preppy", "Glam", "Workwear",
)

# Faixa de temperatura suportada: o modelo é treinado nela e não precisa extrapolar.
TEMP_MIN, TEMP_MAX = -20, 50


class FaixaClima(StrEnum):
    """Faixa de clima usada pelo catálogo. O valor ("Q", "N"...) é o gravado nos votos."""

    QUENTE = "Q"       # >= 22°C
    AMENO = "N"        # 15°C a 21,9°C
    FRIO = "F"         # 10°C a 14,9°C
    MUITO_FRIO = "MF"  # < 10°C

    @classmethod
    def da_temperatura(cls, temperatura: float) -> "FaixaClima":
        if temperatura >= 22:
            return cls.QUENTE
        if temperatura >= 15:
            return cls.AMENO
        if temperatura >= 10:
            return cls.FRIO
        return cls.MUITO_FRIO

    @property
    def rotulo(self) -> str:
        return {"Q": "Quente", "N": "Ameno", "F": "Frio", "MF": "Muito Frio"}[self.value]


@dataclass(frozen=True)
class Cenario:
    """Objeto de valor: só existe se for válido (gênero, estilo e temperatura conhecidos)."""

    temperatura: float
    genero: str
    estilo: str

    def __post_init__(self) -> None:
        if self.genero not in GENEROS:
            raise CenarioInvalido(f"Gênero inválido. Use: {', '.join(GENEROS)}.")
        if self.estilo not in ESTILOS:
            raise CenarioInvalido(f"Estilo inválido. Use: {', '.join(ESTILOS)}.")
        if not isinstance(self.temperatura, (int, float)) or not math.isfinite(self.temperatura):
            raise CenarioInvalido("Temperatura inválida.")
        if not TEMP_MIN <= self.temperatura <= TEMP_MAX:
            raise CenarioInvalido(f"A temperatura deve estar entre {TEMP_MIN}°C e {TEMP_MAX}°C.")

    @property
    def faixa_clima(self) -> FaixaClima:
        return FaixaClima.da_temperatura(self.temperatura)
