from flask import Blueprint, jsonify, request

from app.services import estilista, feedback

feedback_bp = Blueprint("feedback", __name__)


@feedback_bp.route("/", methods=["POST"])
def registrar_voto():
    """Recebe {temperatura, genero, estilo, look: {cima, baixo, casaco}, voto: 1 | -1}."""
    try:
        feedback.salvar_voto(request.get_json(silent=True))
    except feedback.VotoInvalido as e:
        return jsonify({"status": "error", "message": str(e)}), 400
    estilista.agendar_retreino()
    return jsonify({"status": "success", "message": "Voto registrado! O modelo vai aprender com ele.",
                    "votos": feedback.resumo()}), 201


@feedback_bp.route("/", methods=["GET"])
def resumo_votos():
    return jsonify(feedback.resumo())
