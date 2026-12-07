"""Repositório de votos em CSV (BACKEND/data/feedback.csv, fora do Git)."""
import csv
import threading
from dataclasses import asdict
from pathlib import Path

from app.dominio.feedback import Voto

# Ordem e nomes das colunas do arquivo (compatível com os votos já gravados).
CAMPOS = ["data_hora", "temperatura", "genero", "estilo", "clima", "cima", "baixo", "casaco", "voto"]


class RepositorioVotosCsv:
    def __init__(self, caminho: Path):
        self.caminho = Path(caminho)
        self._lock = threading.Lock()

    def salvar(self, voto: Voto) -> None:
        linha = asdict(voto)
        linha["voto"] = linha.pop("valor")
        with self._lock:
            self.caminho.parent.mkdir(parents=True, exist_ok=True)
            novo = not self.caminho.exists()
            with open(self.caminho, "a", newline="", encoding="utf-8") as f:
                escritor = csv.DictWriter(f, fieldnames=CAMPOS)
                if novo:
                    escritor.writeheader()
                escritor.writerow(linha)

    def listar(self) -> list[Voto]:
        if not self.caminho.exists():
            return []
        with open(self.caminho, newline="", encoding="utf-8") as f:
            return [
                Voto(
                    data_hora=l["data_hora"], temperatura=float(l["temperatura"]), genero=l["genero"],
                    estilo=l["estilo"], clima=l["clima"], cima=l["cima"], baixo=l["baixo"],
                    casaco=l["casaco"], valor=int(l["voto"]),
                )
                for l in csv.DictReader(f)
            ]
