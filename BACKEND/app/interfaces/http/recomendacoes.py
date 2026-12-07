from flask import Blueprint, jsonify, request

from app.dominio.erros import CenarioInvalido
from app.interfaces.http import casos_de_uso

recomendacoes_bp = Blueprint("recomendacoes", __name__)


def _ler_temperatura_simulada(texto: str | None) -> float | None:
    """None quando não há simulação. Aceita vírgula decimal ("14,5")."""
    if texto is None or texto.strip() == "":
        return None
    try:
        return float(texto.replace(",", "."))
    except ValueError:
        raise CenarioInvalido("Temperatura simulada inválida.")


@recomendacoes_bp.route("/", methods=["GET"])
def recomendar():
    resposta = casos_de_uso().recomendar_look.executar(
        genero=request.args.get("genero", "unisex"),
        estilo=request.args.get("estilo", "Casual"),
        temperatura_simulada=_ler_temperatura_simulada(request.args.get("temp", type=str)),
        local=request.args.get("local"),
    )
    return jsonify(resposta)
