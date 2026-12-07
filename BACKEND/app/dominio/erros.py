"""Erros de negócio. As interfaces (HTTP, CLI) os traduzem para a resposta adequada."""


class ErroDominio(ValueError):
    """Base: uma regra de negócio foi violada pelos dados recebidos."""


class CenarioInvalido(ErroDominio):
    """Temperatura, gênero ou estilo fora do que o sistema aceita."""


class VotoInvalido(ErroDominio):
    """Voto que não pode virar dado de treino (valor errado ou peça fora do catálogo)."""
