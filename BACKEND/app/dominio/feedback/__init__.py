"""Subdomínio de feedback: votos 👍/👎 dos usuários, a fonte de dados REAIS do modelo."""
from app.dominio.feedback.repositorio import RepositorioVotos
from app.dominio.feedback.voto import Voto, resumo, saldo_por_peca

__all__ = ["RepositorioVotos", "Voto", "resumo", "saldo_por_peca"]
