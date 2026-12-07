"""Estilista em produção: carrega as árvores sob demanda e as troca após cada retreino.

- EstilistaSklearn implementa a porta Estilista do domínio. Na primeira previsão carrega
  o modelo do disco; se não existir (ou for de uma versão antiga), treina na hora.
- AgendadorRetreinoEmThread implementa a porta AgendadorRetreino: retreina em segundo
  plano e troca o modelo em memória sem travar as requisições.
"""
import threading
from collections.abc import Callable

from app.dominio.vestuario import Cenario, Look
from app.infraestrutura.ml.arvores import ArvoresEstilista
from app.infraestrutura.ml.repositorio_modelo import RepositorioModeloJoblib


class EstilistaSklearn:
    def __init__(self, repositorio: RepositorioModeloJoblib, treinar: Callable[[], ArvoresEstilista]):
        self.repositorio = repositorio
        self.treinar = treinar
        self._modelo: ArvoresEstilista | None = None
        self._lock = threading.Lock()

    def obter(self) -> ArvoresEstilista:
        """O modelo atual (carregando ou treinando na primeira chamada)."""
        if self._modelo is not None:
            return self._modelo
        with self._lock:
            if self._modelo is None:
                self._modelo = self._carregar_ou_treinar()
        return self._modelo

    def substituir(self, modelo: ArvoresEstilista) -> None:
        """Troca atômica: as próximas requisições já usam o modelo novo."""
        with self._lock:
            self._modelo = modelo

    def prever(self, cenario: Cenario) -> Look:
        return self.obter().prever(cenario)

    def explicar(self, cenario: Cenario) -> dict[str, list[str]]:
        return self.obter().explicar(cenario)

    def _carregar_ou_treinar(self) -> ArvoresEstilista:
        if self.repositorio.existe():
            try:
                return self.repositorio.carregar()
            except Exception as e:
                print(f" Modelo salvo inválido ({e}). Retreinando...")
        return self.treinar()


class AgendadorRetreinoEmThread:
    """Retreina enquanto houver votos novos; votos que chegam durante o treino entram na rodada seguinte."""

    def __init__(self, treinar: Callable[[], ArvoresEstilista], ao_concluir: Callable[[ArvoresEstilista], None]):
        self.treinar = treinar
        self.ao_concluir = ao_concluir
        self._lock = threading.Lock()
        self._rodando = False
        self._pendente = False

    def agendar(self) -> None:
        with self._lock:
            if self._rodando:
                self._pendente = True
                return
            self._rodando = True
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self) -> None:
        try:
            while True:
                with self._lock:
                    self._pendente = False
                self.ao_concluir(self.treinar())
                with self._lock:
                    if not self._pendente:
                        self._rodando = False
                        return
        except Exception as e:
            print(f" Falha no retreino automático: {e}")
            with self._lock:
                self._rodando = False


class SemRetreino:
    """Usado quando RETREINO_AUTOMATICO=0: os votos são salvos, mas o modelo só muda no próximo treino manual."""

    def agendar(self) -> None:
        pass
