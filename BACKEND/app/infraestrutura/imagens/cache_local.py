"""Fotos das peças a partir de um cache local (BACKEND/data/fotos), montado por scripts/baixar_fotos.py.

Implementa a porta ProvedorImagens: responde na hora, sem rede. Para peças sem foto no
cache (ou se o cache ainda não foi baixado), delega a um provedor de reserva.

Estrutura em disco:
    data/fotos/indice.json        {"Saia Plissada": {"women": ["saia-plissada/women_1.jpg", ...], "men": [...]}, ...}
    data/fotos/<peca>/<genero>_<n>.jpg
"""
import json
import random
from pathlib import Path

from app.dominio.recomendacao.portas import ProvedorImagens
from app.infraestrutura.imagens.categorias import GENERO_NO_DATASET

NOME_INDICE = "indice.json"


class ImagensCacheLocal:
    def __init__(self, diretorio: Path, reserva: ProvedorImagens, url_base: str = "/fotos"):
        self.diretorio = Path(diretorio)
        self.reserva = reserva
        self.url_base = url_base.rstrip("/")
        self._indice: dict[str, dict[str, list[str]]] | None = None

    @property
    def indice(self) -> dict[str, dict[str, list[str]]]:
        if self._indice is None:
            arquivo = self.diretorio / NOME_INDICE
            self._indice = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else {}
            if not self._indice:
                print(" Cache de fotos vazio: rode scripts/baixar_fotos.py para fotos instantâneas.")
        return self._indice

    def buscar(self, peca: str | None, genero: str) -> str | None:
        if not peca or peca == "Nada":
            return None
        foto = self._escolher(peca, genero)
        return f"{self.url_base}/{foto}" if foto else self.reserva.buscar(peca, genero)

    def imagem_calcado(self) -> str:
        return self.reserva.imagem_calcado()

    def _escolher(self, peca: str, genero: str) -> str | None:
        por_genero = self.indice.get(peca, {})
        alvo = GENERO_NO_DATASET.get(genero)
        # Prefere fotos do mesmo gênero; senão (ex.: saia na seção masculina), qualquer uma.
        opcoes = por_genero.get(alvo, []) if alvo else []
        opcoes = opcoes or [f for fotos in por_genero.values() for f in fotos]
        opcoes = [f for f in opcoes if (self.diretorio / f).is_file()]
        return random.choice(opcoes) if opcoes else None
