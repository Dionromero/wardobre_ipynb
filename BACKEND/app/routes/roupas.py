from flask import Blueprint, jsonify, request

roupas_bp = Blueprint("roupas", __name__)

# Armazenamento volátil em memória (sem banco de dados persistente).
roupas_db = []


@roupas_bp.route("/", methods=["POST"])
def create_cloth():
    data = request.get_json(silent=True) or {}
    nova_roupa = {
        "id": len(roupas_db) + 1,
        "name": data.get("name"),
        "image_path": data.get("image_path"),
        "tags": data.get("tags", []),
    }
    roupas_db.append(nova_roupa)
    return jsonify({"msg": "Roupa cadastrada com sucesso!", "dados": nova_roupa}), 201


@roupas_bp.route("/", methods=["GET"])
def list_clothes():
    return jsonify(roupas_db)
