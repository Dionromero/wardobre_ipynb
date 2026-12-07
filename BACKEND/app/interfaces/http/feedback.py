from flask import Blueprint, jsonify, request

from app.dominio.erros import VotoInvalido
from app.interfaces.http import casos_de_uso

feedback_bp = Blueprint("feedback", __name__)


@feedback_bp.route("/", methods=["POST"])
def registrar_voto():
    """Recebe {temperatura, genero, estilo, look: {cima, baixo, casaco}, voto: 1 | -1}."""
    dados = request.get_json(silent=True)
    if not isinstance(dados, dict):
        raise VotoInvalido("Envie um JSON com temperatura, genero, estilo, look e voto.")
    try:
        temperatura = float(dados.get("temperatura"))
    except (TypeError, ValueError):
        raise VotoInvalido("Temperatura inválida.")
    look = dados.get("look") or {}
    if not isinstance(look, dict):
        raise VotoInvalido("O look deve ser um objeto {cima, baixo, casaco}.")

    votos = casos_de_uso().registrar_voto.executar(
        temperatura=temperatura,
        genero=dados.get("genero"),
        estilo=dados.get("estilo"),
        look=look,
        valor=dados.get("voto"),
    )
    return jsonify({"status": "success", "message": "Voto registrado! O modelo vai aprender com ele.",
                    "votos": votos}), 201


@feedback_bp.route("/", methods=["GET"])
def resumo_votos():
    return jsonify(casos_de_uso().resumir_votos.executar())
