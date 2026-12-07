"""Wardrobe IA: app factory do Flask."""
from flask import Flask
from flask_cors import CORS

from app import config


def create_app() -> Flask:
    app = Flask(__name__)
    CORS(app, resources={r"/*": {"origins": config.CORS_ORIGINS}})

    from app.routes.clima import clima_bp
    from app.routes.feedback import feedback_bp
    from app.routes.recomendacoes import recomendacoes_bp
    from app.routes.roupas import roupas_bp

    app.register_blueprint(recomendacoes_bp, url_prefix="/recomendar")
    app.register_blueprint(clima_bp, url_prefix="/api/clima")
    app.register_blueprint(roupas_bp, url_prefix="/api/clothes")
    app.register_blueprint(feedback_bp, url_prefix="/api/feedback")

    @app.route("/")
    def home():
        return "<h1>Servidor Neural Online </h1>"

    return app
