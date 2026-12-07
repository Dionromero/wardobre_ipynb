from flask import Blueprint, jsonify

from app.aplicacao.clima import ClimaIndisponivel
from app.interfaces.http import casos_de_uso

clima_bp = Blueprint("clima", __name__)


@clima_bp.route("/", methods=["GET"])
def get_weather():
    # Retorna os DADOS COMPLETOS (atual + previsão); o frontend monta a tabela.
    try:
        return jsonify(casos_de_uso().consultar_clima.executar())
    except ClimaIndisponivel as e:
        return jsonify({"error": str(e)}), 503
