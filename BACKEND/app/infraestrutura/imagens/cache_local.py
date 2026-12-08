"""Fotos das peças a partir de um cache local (BACKEND/data/fotos), montado por scripts/baixar_fotos.py.

Implementa a porta ProvedorImagens: responde na hora, sem rede. Para peças sem foto no
cache (ou se o cache ainda não foi baixado), delega a um provedor de reserva.

Estrutura em disco:
    data/fotos/indice.json        {"Saia Mídi": {"women": [{"arquivo": "saia-midi/women_1.jpg",
                                                        "estilos": ["Formal", "Minimalista"]}, ...],
                                             "men": [...]}, ...}
    ("estilos" = estilos da peça com que a foto combina, ver imagens/visual.py. O formato antigo,
    só o caminho do arquivo, continua aceito: a foto vale para qualquer estilo.)
    data/fotos/<peca>/<genero>_<n>.jpg
"""
import json
import random
from dataclasses import dataclass
from pathlib import Path

from app.dominio.recomendacao.portas import ProvedorImagens
from app.dominio.vestuario import CATALOGO
from app.infraestrutura.imagens.categorias import GENERO_NO_DATASET

NOME_INDICE = "indice.json"


class ImagensCacheLocal:
    def __init__(self, diretorio: Path, reserva: ProvedorImagens, url_base: str = "/fotos"):
        self.diretorio = Path(diretorio)
        self.reserva = reserva
        self.url_base = url_base.rstrip("/")
        self._indice: dict[str, dict[str, list[_Foto]]] | None = None

    @property
    def indice(self) -> dict[str, dict[str, list[_Foto]]]:
        if self._indice is None:
            arquivo = self.diretorio / NOME_INDICE
            bruto = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else {}
            self._indice = {peca: {genero: [_Foto.de(f) for f in fotos] for genero, fotos in por_genero.items()}
                            for peca, por_genero in bruto.items()}
            if not self._indice:
                print(" Cache de fotos vazio: rode scripts/baixar_fotos.py para fotos instantâneas.")
        return self._indice

    def buscar(self, peca: str | None, genero: str, estilo: str | None = None) -> str | None:
        if not peca or peca == "Nada":
            return None
        foto = self._escolher(peca, genero, estilo)
        return f"{self.url_base}/{foto}" if foto else self.reserva.buscar(peca, genero, estilo)

    def imagem_calcado(self) -> str:
        return self.reserva.imagem_calcado()

    def _escolher(self, peca: str, genero: str, estilo: str | None) -> str | None:
        por_genero = self.indice.get(peca, {})
        alvo = GENERO_NO_DATASET.get(genero)
        todas = [f for fotos in por_genero.values() for f in fotos]
        # Masculino e feminino: primeiro as fotos da seção do próprio gênero. A do outro gênero
        # só serve para peça unissex do catálogo (camisa social, chino...): nunca uma peça
        # feminina no look masculino. Unissex: qualquer uma. Dentro de cada grupo, primeiro as
        # fotos que combinam com o estilo; o gênero pesa mais que o estilo. Sem foto, a reserva.
        proprias = por_genero.get(alvo, []) if alvo else todas
        outras = todas if alvo and peca in CATALOGO and CATALOGO[peca].unissex else []
        for grupo in (proprias, outras):
            existentes = [f for f in grupo if (self.diretorio / f.arquivo).is_file()]
            do_estilo = [f for f in existentes if f.combina(estilo)]
            if do_estilo or existentes:
                return random.choice(do_estilo or existentes).arquivo
        return None


@dataclass(frozen=True)
class _Foto:
    arquivo: str
    estilos: frozenset[str] | None  # None = índice antigo, sem estilos: vale para todos

    @classmethod
    def de(cls, item: str | dict) -> "_Foto":
        if isinstance(item, str):
            return cls(item, None)
        return cls(item["arquivo"], frozenset(item["estilos"]) if "estilos" in item else None)

    def combina(self, estilo: str | None) -> bool:
        return estilo is None or self.estilos is None or estilo in self.estilos
