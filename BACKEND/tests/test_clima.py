"""Adaptador da WeatherAPI: converte a resposta para o formato que o frontend usa (sem rede)."""
from app.infraestrutura.clima.weatherapi import ClimaWeatherApi, _converter


def _hora(epoch, temp):
    return {"time_epoch": epoch, "time": f"2026-12-07 {epoch // 3600:02d}:00", "temp_c": temp, "humidity": 70,
            "chance_of_rain": 40, "wind_kph": 10.0, "condition": {"text": "Parcialmente nublado"}}


def test_converte_resposta_e_mostra_so_as_proximas_horas():
    resposta = {
        "location": {"name": "Curitiba"},
        "current": {"last_updated_epoch": 10 * 3600, "temp_c": 18.5, "humidity": 80, "wind_kph": 12.2,
                    "condition": {"text": "Chuva fraca"}},
        "forecast": {"forecastday": [{"hour": [_hora(h * 3600, 15 + h % 5) for h in range(24)]},
                                     {"hour": [_hora((24 + h) * 3600, 16) for h in range(24)]}]},
    }
    dados = _converter(resposta)
    horas = dados["forecast"]["forecastday"][0]["hour"]
    assert dados["location"]["name"] == "Curitiba" and dados["current"]["temp_c"] == 18.5
    assert dados["current"]["condition"]["text"] == "Chuva fraca"
    assert len(horas) == 24 and horas[0]["time"].endswith("09:00")  # a partir de 1 h antes da leitura atual
    assert set(horas[0]) == {"time", "temp_c", "humidity", "chance_of_rain", "wind_kph", "condition"}


def test_sem_chave_nao_consulta():
    clima = ClimaWeatherApi(None, "Curitiba")
    assert clima.configurado is False and clima.previsao() is None
