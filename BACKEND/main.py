"""Ponto de entrada do servidor.

Desenvolvimento:  python main.py
Produção:         gunicorn "main:app" -b 0.0.0.0:5000
"""
from app import config, create_app

app = create_app()

if __name__ == "__main__":
    print("\n" + "=" * 40)
    print(" SERVIDOR INICIADO!")
    print(f" API: http://127.0.0.1:{config.PORT}")
    print("=" * 40 + "\n")
    app.run(debug=config.DEBUG, host=config.HOST, port=config.PORT)
