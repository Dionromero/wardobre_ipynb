"""Wardrobe IA: backend organizado em camadas (Domain-Driven Design).

    interfaces/      HTTP (Flask)                 -> traduz requisições em chamadas de casos de uso
    aplicacao/       casos de uso                 -> orquestra domínio e portas
    dominio/         regras de negócio (puras)    -> catálogo, cenário, look, votos
    infraestrutura/  scikit-learn, CSV, APIs      -> implementa as portas do domínio
    container.py     raiz de composição           -> liga cada porta à implementação

Dependências sempre apontam para dentro: interfaces -> aplicacao -> dominio <- infraestrutura.
"""


def create_app(*args, **kwargs):
    """Atalho para app.interfaces.http.create_app (usado por main.py e pelo gunicorn)."""
    from app.interfaces.http import create_app as _create_app

    return _create_app(*args, **kwargs)
