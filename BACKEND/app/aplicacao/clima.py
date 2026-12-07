"""Caso de uso: consultar o clima real (atual + previsão por hora)."""
from app.dominio.recomendacao.portas import ProvedorClima


class ClimaIndisponivel(Exception):
    pass


class ConsultarClima:
    def __init__(self, clima: ProvedorClima):
        self.clima = clima

    def executar(self) -> dict:
        if not self.clima.configurado:
            raise ClimaIndisponivel(
                "Chave de clima não configurada: copie BACKEND/.env.example para BACKEND/.env e preencha "
                "WEATHERAPI_KEY (weatherapi.com) ou API_KEY (OpenWeatherMap)."
            )
        dados = self.clima.previsao()
        if not dados:
            raise ClimaIndisponivel("Clima indisponível")
        return dados
