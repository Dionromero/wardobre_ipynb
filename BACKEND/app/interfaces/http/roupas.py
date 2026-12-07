from flask import Blueprint, jsonify, request

from app.interfaces.http import casos_de_uso

roupas_bp = Blueprint("roupas", __name__)


@roupas_bp.route("/", methods=["POST"])
def create_cloth():
    data = request.get_json(silent=True) or {}
    nova_roupa = casos_de_uso().cadastrar_roupa.executar(
        name=data.get("name"), image_path=data.get("image_path"), tags=data.get("tags", [])
    )
    return jsonify({"msg": "Roupa cadastrada com sucesso!", "dados": nova_roupa}), 201


@roupas_bp.route("/", methods=["GET"])
def list_clothes():
    return jsonify(casos_de_uso().listar_roupas.executar())
