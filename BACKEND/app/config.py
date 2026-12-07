"""Configuração centralizada: caminhos do projeto e variáveis de ambiente."""
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent
FRONTEND_DIR = ROOT_DIR / "FRONTEND"
MODELS_DIR = BACKEND_DIR / "models"
DATA_DIR = BACKEND_DIR / "data"
EVIDENCIAS_DIR = BACKEND_DIR / "evidencias_testes"

load_dotenv(BACKEND_DIR / ".env")

API_KEY = os.getenv("API_KEY")
MODEL_PATH = Path(os.getenv("MODEL_PATH", MODELS_DIR / "estilista_arvore.joblib"))
CIDADE_PADRAO = os.getenv("CIDADE_PADRAO", "Curitiba")
TEMP_PADRAO = float(os.getenv("TEMP_PADRAO", "22.0"))
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")
DEBUG = os.getenv("FLASK_DEBUG", "1") == "1"
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "5000"))
# Desative (USAR_DATASET_IMAGENS=0) para não acessar o Hugging Face.
USAR_DATASET_IMAGENS = os.getenv("USAR_DATASET_IMAGENS", "1") == "1"
# Votos 👍/👎 dos usuários (anônimos) e retreino automático após cada voto.
FEEDBACK_PATH = Path(os.getenv("FEEDBACK_PATH", DATA_DIR / "feedback.csv"))
RETREINO_AUTOMATICO = os.getenv("RETREINO_AUTOMATICO", "1") == "1"
