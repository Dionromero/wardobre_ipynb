"""Caso de uso: recomendar um look para o cenário (clima real ou temperatura simulada)."""
from app.dominio.recomendacao.portas import Estilista, ProvedorClima, ProvedorImagens
from app.dominio.vestuario import TEMP_MAX, TEMP_MIN, Cenario
from app.dominio.vestuario.catalogo import PARTES_DO_LOOK


class RecomendarLook:
    def __init__(self, estilista: Estilista, clima: ProvedorClima, imagens: ProvedorImagens,
                 cidade_padrao: str, temperatura_padrao: float):
        self.estilista = estilista
        self.clima = clima
        self.imagens = imagens
        self.cidade_padrao = cidade_padrao
        self.temperatura_padrao = temperatura_padrao

    def executar(self, genero: str, estilo: str, temperatura_simulada: float | None = None,
                 local: str | None = None) -> dict:
        """Levanta CenarioInvalido se gênero, estilo ou temperatura simulada forem inválidos."""
        local = local or self.cidade_padrao
        simulado = temperatura_simulada is not None
        if simulado:
            cenario = Cenario(temperatura_simulada, genero, estilo)
        else:
            Cenario(self.temperatura_padrao, genero, estilo)  # valida gênero/estilo antes de chamar a API de clima
            cenario = Cenario(self._temperatura_real(local), genero, estilo)

        look = self.estilista.prever(cenario)
        imagens = {parte: self.imagens.buscar(getattr(look, parte), genero, cenario.estilo) for parte in PARTES_DO_LOOK}
        imagens["pes"] = self.imagens.imagem_calcado()

        sufixo = "IA · Simulado" if simulado else "IA"
        return {
            "status": "success",
            "temperatura": round(cenario.temperatura, 1),
            "simulado": simulado,
            "origem_clima": "Simulação manual" if simulado else f"Clima real ({local})",
            "categoria_clima": f"{cenario.faixa_clima.rotulo} ({sufixo})",
            "look": {**look.como_dict(), "pes": "Calçado Ideal"},
            "imagens": imagens,
            "explicacao": self.estilista.explicar(cenario),
        }

    def _temperatura_real(self, local: str) -> float:
        """Temperatura atual da cidade; usa a padrão se a API falhar. Fica dentro da faixa do modelo."""
        try:
            dados = self.clima.previsao(local)
            temp = float(dados["current"]["temp_c"]) if dados else self.temperatura_padrao
        except Exception:
            temp = self.temperatura_padrao
        return min(TEMP_MAX, max(TEMP_MIN, temp))
