"""Votos dos usuários (👍/👎) nos looks recomendados.

Como os votos entram no treino:
  - O catálogo continua sendo o limite: só peças válidas podem ser escolhidas.
  - Entre as peças válidas, cada voto muda a chance de a peça ser sorteada como
    "resposta certa" naquele cenário (estilo + gênero + faixa de clima).
    👍 aumenta o peso, 👎 diminui. Peças bem votadas viram maioria e a árvore passa a escolhê-las.

Privacidade (LGPD): o voto guarda apenas o cenário, o look e o voto. Sem cidade, IP,
nome ou qualquer identificador do usuário.
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

from app.dominio.erros import VotoInvalido
from app.dominio.vestuario import NADA, PARTES_DO_LOOK, Cenario, peca_valida, pecas_validas

VALORES_VOTO = (1, -1)


@dataclass(frozen=True)
class Voto:
    data_hora: str
    temperatura: float
    genero: str
    estilo: str
    clima: str  # FaixaClima no momento do voto ("Q", "N", "F", "MF")
    cima: str
    baixo: str
    casaco: str
    valor: int  # 1 = gostei, -1 = não gostei

    @classmethod
    def registrar(cls, cenario: Cenario, look: dict, valor: int, agora: datetime | None = None) -> "Voto":
        """Cria um voto novo, aplicando as regras: valor ±1 e todas as peças válidas no cenário."""
        if valor not in VALORES_VOTO:
            raise VotoInvalido("O voto deve ser 1 (gostei) ou -1 (não gostei).")
        validas = pecas_validas(cenario)
        pecas = {}
        for parte in PARTES_DO_LOOK:
            peca = (look or {}).get(parte) or NADA
            if not peca_valida(validas, parte, peca):
                raise VotoInvalido(f"Peça '{peca}' não é válida para {parte} neste cenário.")
            pecas[parte] = peca
        return cls(
            data_hora=(agora or datetime.now()).isoformat(timespec="seconds"),
            temperatura=float(cenario.temperatura),
            genero=cenario.genero,
            estilo=cenario.estilo,
            clima=cenario.faixa_clima.value,
            valor=valor,
            **pecas,
        )

    @property
    def gostou(self) -> bool:
        return self.valor > 0


def saldo_por_peca(votos: list[Voto]) -> dict[tuple[str, str, str, str, str], int]:
    """{(estilo, gênero, clima, parte, peça): 👍 - 👎}"""
    saldo: dict = defaultdict(int)
    for v in votos:
        for parte in PARTES_DO_LOOK:
            saldo[(v.estilo, v.genero, v.clima, parte, getattr(v, parte))] += v.valor
    return dict(saldo)


def resumo(votos: list[Voto]) -> dict[str, int]:
    gostei = sum(1 for v in votos if v.gostou)
    return {"total": len(votos), "gostei": gostei, "nao_gostei": len(votos) - gostei}
