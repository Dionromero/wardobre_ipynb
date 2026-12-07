"""Provedor de clima: OpenWeatherMap (implementa a porta ProvedorClima do domínio)."""
import requests

URL_ATUAL = "https://api.openweathermap.org/data/2.5/weather"
URL_PREVISAO = "https://api.openweathermap.org/data/2.5/forecast"


class ClimaOpenWeather:
    def __init__(self, api_key: str | None, cidade_padrao: str):
        self.api_key = api_key
        self.cidade_padrao = cidade_padrao

    @property
    def configurado(self) -> bool:
        return bool(self.api_key)

    def previsao(self, local: str | None = None) -> dict | None:
        """Clima atual + próximas horas no formato que o frontend usa, ou None se falhar."""
        if not self.configurado:
            return None
        return _consultar(self.api_key, local or self.cidade_padrao)


def _consultar(api_key: str, local: str) -> dict | None:
    params = {"appid": api_key, "q": local, "units": "metric", "lang": "pt_br"}
    try:
        r_curr = requests.get(URL_ATUAL, params=params, timeout=5)
        r_curr.raise_for_status()
        curr = r_curr.json()

        r_fore = requests.get(URL_PREVISAO, params={**params, "cnt": 8}, timeout=5)
        r_fore.raise_for_status()
        fore = r_fore.json()

        horas = []
        for item in fore.get("list", []):
            cond = item["weather"][0]["description"].capitalize() if item.get("weather") else ""
            horas.append({
                "time": item["dt_txt"][:16],
                "temp_c": item["main"]["temp"],
                "humidity": item["main"]["humidity"],
                "chance_of_rain": int(round(item.get("pop", 0) * 100)),
                "wind_kph": round(item.get("wind", {}).get("speed", 0) * 3.6, 1),
                "condition": {"text": cond}
            })

        cond_atual = curr["weather"][0]["description"].capitalize() if curr.get("weather") else ""
        return {
            "location": {"name": curr.get("name", local)},
            "current": {
                "temp_c": curr["main"]["temp"],
                "humidity": curr["main"]["humidity"],
                "wind_kph": round(curr.get("wind", {}).get("speed", 0) * 3.6, 1),
                "condition": {"text": cond_atual}
            },
            "forecast": {
                "forecastday": [
                    {"hour": horas}
                ]
            }
        }
    except Exception:
        return None

def processar_dados_para_tabela(dados):
    if not dados or "forecast" not in dados: return []
    lista_final = []
    try:
        horas = dados["forecast"]["forecastday"][0]["hour"]
        for h in horas:
            item = {
                "timestamp": h["time"],
                "temperatura": h["temp_c"],
                "umidade": h["humidity"],
                "chance_of_rain": int(h.get("chance_of_rain", 0)),
                "vento_kph": float(h.get("wind_kph", 0)),
                "condicao": h["condition"]["text"]
            }
            lista_final.append(item)
    except:
        return []
    return lista_final
