"""Guarda as fronteiras do DDD: as dependências só podem apontar para dentro."""
import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parent.parent / "app"

# camada -> módulos que ela NÃO pode importar
PROIBIDOS = {
    "dominio": ("app.aplicacao", "app.infraestrutura", "app.interfaces", "app.container", "app.config",
                "flask", "sklearn", "numpy", "pandas", "joblib", "requests", "datasets"),
    "aplicacao": ("app.infraestrutura", "app.interfaces", "app.container", "app.config", "flask", "sklearn", "requests"),
    "infraestrutura": ("app.aplicacao", "app.interfaces", "app.container", "flask"),
}


def _imports(arquivo: Path) -> set[str]:
    nomes = set()
    for no in ast.walk(ast.parse(arquivo.read_text(encoding="utf-8"))):
        if isinstance(no, ast.Import):
            nomes.update(a.name for a in no.names)
        elif isinstance(no, ast.ImportFrom) and no.module:
            nomes.add(no.module)
    return nomes


@pytest.mark.parametrize("camada", PROIBIDOS)
def test_camada_respeita_suas_fronteiras(camada):
    violacoes = [
        f"{arq.relative_to(APP)} importa {nome}"
        for arq in (APP / camada).rglob("*.py")
        for nome in _imports(arq)
        if any(nome == p or nome.startswith(p + ".") for p in PROIBIDOS[camada])
    ]
    assert violacoes == []
