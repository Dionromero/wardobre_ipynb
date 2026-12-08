"""Configuração do Gunicorn, o servidor de produção.

Uso (a partir de BACKEND/):  .venv/bin/gunicorn main:app
O Gunicorn lê este arquivo sozinho quando ele está na pasta de onde o comando é rodado.

Por que 1 processo com várias threads, e não vários processos:
- o modelo fica em memória e é trocado a cada retreino (thread em segundo plano), e as
  peças cadastradas também ficam em memória. Com vários processos, cada um teria a sua
  cópia: um voto retreinaria só um deles e uma peça cadastrada sumiria nos outros;
- o que segura as requisições é esperar a rede (clima, fotos), não CPU. Threads dão conta
  disso, e a previsão das árvores leva menos de 1 ms.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

bind = f"{os.getenv('HOST', '0.0.0.0')}:{os.getenv('PORT', '5000')}"
workers = 1
worker_class = "gthread"
threads = int(os.getenv("GUNICORN_THREADS", "8"))

# Sem o cache de fotos, uma recomendação pode levar ~15 s buscando imagens no Hugging Face.
timeout = 60
graceful_timeout = 30
keepalive = 5

accesslog = "-"
errorlog = "-"
loglevel = "info"
