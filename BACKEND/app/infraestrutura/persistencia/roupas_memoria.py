"""Repositório de roupas em memória (sem banco de dados: some quando o servidor reinicia)."""
import threading

from app.dominio.guarda_roupa import Roupa


class RepositorioRoupasMemoria:
    def __init__(self):
        self._roupas: list[Roupa] = []
        self._lock = threading.Lock()

    def adicionar(self, name, image_path, tags) -> Roupa:
        with self._lock:
            roupa = Roupa(id=len(self._roupas) + 1, name=name, image_path=image_path, tags=tags if tags is not None else [])
            self._roupas.append(roupa)
        return roupa

    def listar(self) -> list[Roupa]:
        return list(self._roupas)
