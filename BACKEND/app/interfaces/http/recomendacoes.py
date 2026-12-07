import math

from flask import Blueprint, jsonify, request

from app import config
from app.ml.modelo import ESTILOS, GENEROS
from app.ml.treino import TEMP_MAX, TEMP_MIN
from app.services import clima, estilista, imagens

recomendacoes_bp = Blueprint("recomendacoes", __name__)


def _ler_temperatura_simulada(temp_param):
    """Retorna (temp, erro). temp=None quando não há simulação."""
    if temp_param is None or temp_param.strip() == "":
        return None, None
    try:
        temp = float(temp_param.replace(",", "."))
    except ValueError:
        return None, "Temperatura simulada inválida."
    if not math.isfinite(temp) or temp < TEMP_MIN or temp > TEMP_MAX:
        return None, f"A temperatura simulada deve estar entre {TEMP_MIN}°C e {TEMP_MAX}°C."
    return temp, None


def _temperatura_real(local):
    try:
        dados = clima.obter_dados_clima(local)
        return float(dados["current"]["temp_c"]) if dados else config.TEMP_PADRAO
    except Exception:
        return config.TEMP_PADRAO


@recomendacoes_bp.route("/", methods=["GET"])
def recomendar():
    genero = request.args.get("genero", "unisex")
    local = request.args.get("local", config.CIDADE_PADRAO)
    estilo = request.args.get("estilo", "Casual")

    # Whitelist: só aceita valores que o modelo conhece (evita previsões com "vetor zero").
    if genero not in GENEROS:
        return jsonify({"status": "error", "message": f"Gênero inválido. Use: {', '.join(GENEROS)}."}), 400
    if estilo not in ESTILOS:
        return jsonify({"status": "error", "message": f"Estilo inválido. Use: {', '.join(ESTILOS)}."}), 400

    temp, erro = _ler_temperatura_simulada(request.args.get("temp", type=str))
    if erro:
        return jsonify({"status": "error", "message": erro}), 400
    simulado = temp is not None
    if not simulado:
        temp = _temperatura_real(local)

    # --- IA DECIDINDO ---
    pecas = estilista.prever_look(temp, genero, estilo)

    imgs = {
        "cima": imagens.buscar_imagem(pecas["cima"], genero),
        "baixo": imagens.buscar_imagem(pecas["baixo"], genero),
        "casaco": imagens.buscar_imagem(pecas["casaco"], genero) if pecas["casaco"] else None,
        "pes": imagens.IMAGENS_RESERVA["pes"],  # Sapato fixo
    }
    look = {**pecas, "pes": "Calçado Ideal"}

    sufixo = "IA · Simulado" if simulado else "IA"
    return jsonify({
        "status": "success",
        "temperatura": round(temp, 1),
        "simulado": simulado,
        "origem_clima": "Simulação manual" if simulado else f"Clima real ({local})",
        "categoria_clima": f"{estilista.categoria_clima(temp)} ({sufixo})",
        "look": look,
        "imagens": imgs,
        "explicacao": estilista.explicar_look(temp, genero, estilo),
    })
