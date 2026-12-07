"""Provedor de clima: WeatherAPI.com (implementa a porta ProvedorClima do domínio).

Documentação: https://www.weatherapi.com/docs/  (endpoint forecast.json)
"""
import requests

URL_PREVISAO = "https://api.weatherapi.com/v1/forecast.json"
HORAS_DE_PREVISAO = 24


class ClimaWeatherApi:
    def __init__(self, api_key: str | None, cidade_padrao: str):
        self.api_key = api_key
        self.cidade_padrao = cidade_padrao

    @property
    def configurado(self) -> bool:
        return bool(self.api_key)

    def previsao(self, local: str | None = None) -> dict | None:
        """Clima atual + próximas 24 horas no formato que o frontend usa, ou None se falhar."""
        if not self.configurado:
            return None
        params = {"key": self.api_key, "q": local or self.cidade_padrao, "days": 2, "lang": "pt",
                  "aqi": "no", "alerts": "no"}
        try:
            resp = requests.get(URL_PREVISAO, params=params, timeout=5)
            resp.raise_for_status()
            return _converter(resp.json())
        except Exception:
            return None


def _converter(dados: dict) -> dict:
    atual = dados["current"]
    agora = atual.get("last_updated_epoch", 0)
    horas = [h for dia in dados["forecast"]["forecastday"] for h in dia["hour"]]
    # Da hora atual em diante (hoje + amanhã), para a tabela não mostrar horas que já passaram.
    proximas = [h for h in horas if h["time_epoch"] >= agora - 3600][:HORAS_DE_PREVISAO]
    return {
        "location": {"name": dados["location"]["name"]},
        "current": {
            "temp_c": atual["temp_c"],
            "humidity": atual["humidity"],
            "wind_kph": atual["wind_kph"],
            "condition": {"text": atual["condition"]["text"]},
        },
        "forecast": {"forecastday": [{"hour": [
            {
                "time": h["time"],
                "temp_c": h["temp_c"],
                "humidity": h["humidity"],
                "chance_of_rain": h.get("chance_of_rain", 0),
                "wind_kph": h["wind_kph"],
                "condition": {"text": h["condition"]["text"]},
            }
            for h in proximas
        ]}]},
    }
