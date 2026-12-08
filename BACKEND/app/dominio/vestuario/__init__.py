"""Subdomínio de vestuário: cenário, faixas de clima, catálogo de peças e look."""
from app.dominio.vestuario.catalogo import (
    CATALOGO,
    NADA,
    PARTES_DO_LOOK,
    PECAS_POR_PARTE,
    Peca,
    cobertura_catalogo,
    peca_valida,
    pecas_validas,
)
from app.dominio.vestuario.cenario import ESTILOS, GENEROS, TEMP_MAX, TEMP_MIN, Cenario, FaixaClima
from app.dominio.vestuario.estilismo import melhor_look, pontuar_look
from app.dominio.vestuario.look import Look

__all__ = [
    "CATALOGO", "NADA", "PARTES_DO_LOOK", "PECAS_POR_PARTE", "Peca", "cobertura_catalogo", "peca_valida",
    "pecas_validas", "ESTILOS", "GENEROS", "TEMP_MAX", "TEMP_MIN", "Cenario", "FaixaClima", "Look",
    "melhor_look", "pontuar_look",
]
