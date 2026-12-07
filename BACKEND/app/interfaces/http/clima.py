from flask import Blueprint, jsonify

from app import config
from app.services import clima

clima_bp = Blueprint("clima", __name__)


@clima_bp.route("/", methods=["GET"])
def get_weather():
    # Retorna os DADOS COMPLETOS (Current + Forecast); o JavaScript monta a tabela.
    if not config.API_KEY:
        return jsonify({"error": "API_KEY da OpenWeatherMap não configurada: copie BACKEND/.env.example para BACKEND/.env e preencha API_KEY."}), 503
    dados = clima.obter_dados_clima()
    if not dados:
        return jsonify({"error": "Clima indisponível"}), 503
    return jsonify(dados)
