"""Carrega as árvores de decisão (sob demanda) e gera a recomendação de look."""
import threading

import joblib

from app import config
from app.ml.modelo import Estilista, preparar_dados_entrada
from app.ml.treino import treinar_agora

_modelo = None
_lock = threading.Lock()


def obter_modelo() -> Estilista:
    """Retorna o modelo treinado, treinando-o se o arquivo não existir ou estiver corrompido."""
    global _modelo
    if _modelo is not None:
        return _modelo
    with _lock:
        if _modelo is not None:
            return _modelo
        if not config.MODEL_PATH.exists():
            treinar_agora()
        try:
            modelo = joblib.load(config.MODEL_PATH)
        except Exception:
            print(" Modelo corrompido. Retreinando...")
            treinar_agora()
            modelo = joblib.load(config.MODEL_PATH)
        print(" IA Pronta para uso.")
        _modelo = modelo
    return _modelo


_retreino_rodando = False
_retreino_pendente = False


def _loop_retreino():
    """Retreina enquanto houver votos novos e troca o modelo em memória ao final."""
    global _modelo, _retreino_rodando, _retreino_pendente
    try:
        while True:
            with _lock:
                _retreino_pendente = False
            treinar_agora()
            novo = joblib.load(config.MODEL_PATH)
            with _lock:
                _modelo = novo  # troca atômica: as próximas requisições já usam o modelo novo
                if not _retreino_pendente:
                    _retreino_rodando = False
                    return
    except Exception as e:
        print(f" Falha no retreino automático: {e}")
        with _lock:
            _retreino_rodando = False


def agendar_retreino() -> None:
    """Dispara o retreino em segundo plano (votos que chegam durante o treino entram na rodada seguinte)."""
    global _retreino_rodando, _retreino_pendente
    if not config.RETREINO_AUTOMATICO:
        return
    with _lock:
        if _retreino_rodando:
            _retreino_pendente = True
            return
        _retreino_rodando = True
    threading.Thread(target=_loop_retreino, daemon=True).start()


def prever_look(temp: float, genero: str, estilo: str) -> dict:
    previsao = obter_modelo().predict(preparar_dados_entrada(temp, genero, estilo))
    casaco = str(previsao["casaco"][0])
    return {
        "cima": str(previsao["cima"][0]),
        "baixo": str(previsao["baixo"][0]),
        "casaco": None if casaco == "Nada" else casaco,
    }


def explicar_look(temp: float, genero: str, estilo: str) -> dict:
    """Perguntas que cada árvore fez até escolher a peça (caminho da decisão)."""
    return obter_modelo().explicar(temp, genero, estilo)


def categoria_clima(temp: float) -> str:
    if temp < 10:
        return "Muito Frio"
    if temp < 15:
        return "Frio"
    if temp < 22:
        return "Ameno"
    return "Quente"
