"""Guarda e carrega o modelo treinado em disco (joblib)."""
from pathlib import Path

import joblib

from app.infraestrutura.ml.arvores import ArvoresEstilista


class RepositorioModeloJoblib:
    def __init__(self, caminho: Path):
        self.caminho = Path(caminho)

    def existe(self) -> bool:
        return self.caminho.exists()

    def carregar(self) -> ArvoresEstilista:
        modelo = joblib.load(self.caminho)
        if not isinstance(modelo, ArvoresEstilista):
            raise TypeError(f"{self.caminho} não contém um ArvoresEstilista (modelo de versão antiga?).")
        return modelo

    def salvar(self, modelo: ArvoresEstilista) -> None:
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(modelo, self.caminho)
