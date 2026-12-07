"""Votos dos usuários (👍/👎) nos looks recomendados: a fonte de dados REAIS do modelo.

Como os votos entram no treino (ver app/ml/treino.py):
  - O catálogo de regras continua sendo o limite: só peças válidas podem ser escolhidas.
  - Entre as peças válidas, cada voto muda a chance de a peça ser sorteada como
    "resposta certa" naquele cenário (estilo + gênero + faixa de clima).
    👍 aumenta o peso, 👎 diminui. Peças bem votadas viram maioria e a árvore passa a escolhê-las.

Privacidade (LGPD): grava apenas o cenário, o look e o voto. Sem cidade, IP, nome ou
qualquer identificador do usuário.
"""
import csv
import threading
from collections import defaultdict
from datetime import datetime

from app import config
from app.ml.modelo import ESTILOS, GENEROS, PARTES
from app.ml.regras import filtrar

CAMPOS = ["data_hora", "temperatura", "genero", "estilo", "clima", "cima", "baixo", "casaco", "voto"]
_lock = threading.Lock()


class VotoInvalido(ValueError):
    pass


def validar_voto(dados: dict) -> dict:
    """Confere o payload e devolve o registro pronto para salvar (ou levanta VotoInvalido)."""
    from app.ml.treino import TEMP_MAX, TEMP_MIN  # import local evita ciclo treino <-> feedback

    if not isinstance(dados, dict):
        raise VotoInvalido("Envie um JSON com temperatura, genero, estilo, look e voto.")
    try:
        temp = float(dados.get("temperatura"))
    except (TypeError, ValueError):
        raise VotoInvalido("Temperatura inválida.")
    if not TEMP_MIN <= temp <= TEMP_MAX:
        raise VotoInvalido(f"A temperatura deve estar entre {TEMP_MIN}°C e {TEMP_MAX}°C.")
    genero, estilo = dados.get("genero"), dados.get("estilo")
    if genero not in GENEROS:
        raise VotoInvalido("Gênero inválido.")
    if estilo not in ESTILOS:
        raise VotoInvalido("Estilo inválido.")
    voto = dados.get("voto")
    if voto not in (1, -1):
        raise VotoInvalido("O voto deve ser 1 (gostei) ou -1 (não gostei).")

    look = dados.get("look") or {}
    gabarito, clima = filtrar(None, temp, genero, estilo)
    registro = {"data_hora": datetime.now().isoformat(timespec="seconds"), "temperatura": temp,
                "genero": genero, "estilo": estilo, "clima": clima, "voto": voto}
    for parte in PARTES:
        peca = look.get(parte) or "Nada"
        valida = peca in gabarito[parte] or (peca == "Nada" and not gabarito[parte])
        if not valida:
            raise VotoInvalido(f"Peça '{peca}' não é válida para {parte} neste cenário.")
        registro[parte] = peca
    return registro


def salvar_voto(dados: dict) -> dict:
    registro = validar_voto(dados)
    caminho = config.FEEDBACK_PATH
    with _lock:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        novo = not caminho.exists()
        with open(caminho, "a", newline="", encoding="utf-8") as f:
            escritor = csv.DictWriter(f, fieldnames=CAMPOS)
            if novo:
                escritor.writeheader()
            escritor.writerow(registro)
    return registro


def carregar_votos(caminho=None) -> list[dict]:
    caminho = caminho or config.FEEDBACK_PATH
    if not caminho.exists():
        return []
    with open(caminho, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def saldo_por_peca(votos=None) -> dict:
    """{(estilo, genero, clima, parte, peça): 👍 - 👎}"""
    saldo = defaultdict(int)
    for v in carregar_votos() if votos is None else votos:
        for parte in PARTES:
            saldo[(v["estilo"], v["genero"], v["clima"], parte, v[parte])] += int(v["voto"])
    return dict(saldo)


def resumo() -> dict:
    votos = carregar_votos()
    positivos = sum(1 for v in votos if int(v["voto"]) > 0)
    return {"total": len(votos), "gostei": positivos, "nao_gostei": len(votos) - positivos}
