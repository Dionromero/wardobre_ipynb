"""API HTTP (Flask): cria o app, registra as rotas e traduz erros do domínio em respostas."""
from flask import Flask, current_app, jsonify, send_from_directory
from flask_cors import CORS

from app import config
from app.container import Container, montar_container
from app.dominio.erros import ErroDominio


def create_app(container: Container | None = None) -> Flask:
    app = Flask(__name__)
    CORS(app, resources={r"/*": {"origins": config.CORS_ORIGINS}})
    app.extensions["wardrobe"] = container or montar_container()

    from app.interfaces.http.clima import clima_bp
    from app.interfaces.http.feedback import feedback_bp
    from app.interfaces.http.recomendacoes import recomendacoes_bp
    from app.interfaces.http.roupas import roupas_bp

    app.register_blueprint(recomendacoes_bp, url_prefix="/recomendar")
    app.register_blueprint(clima_bp, url_prefix="/api/clima")
    app.register_blueprint(roupas_bp, url_prefix="/api/clothes")
    app.register_blueprint(feedback_bp, url_prefix="/api/feedback")

    @app.errorhandler(ErroDominio)
    def erro_de_negocio(erro: ErroDominio):
        return jsonify({"status": "error", "message": str(erro)}), 400

    @app.route("/fotos/<path:arquivo>")
    def foto(arquivo: str):
        # Fotos do cache local (scripts/baixar_fotos.py); send_from_directory bloqueia "../".
        return send_from_directory(config.FOTOS_DIR, arquivo, max_age=7 * 24 * 3600)

    @app.route("/")
    def home():
        return "<h1>Wardrobe IA: API online</h1>"

    return app


def casos_de_uso() -> Container:
    """Container do app atual (usado pelas rotas)."""
    return current_app.extensions["wardrobe"]
