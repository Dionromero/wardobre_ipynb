"""Casos de uso com dublês: provam que a aplicação não depende de Flask, sklearn nem rede."""
import pytest

from app.aplicacao.clima import ClimaIndisponivel, ConsultarClima
from app.aplicacao.recomendar_look import RecomendarLook
from app.aplicacao.treinar_estilista import TreinarEstilista
from app.aplicacao.votos import RegistrarVoto, ResumirVotos
from app.dominio.erros import CenarioInvalido, VotoInvalido
from tests.conftest import ClimaFalso, EstilistaFalso, ImagensFalsas, RetreinoEspiao, VotosEmMemoria


def recomendador(clima=None, estilista=None):
    return RecomendarLook(estilista or EstilistaFalso(), clima or ClimaFalso(), ImagensFalsas(), "Curitiba", 22.0)


def test_recomendacao_simulada():
    r = recomendador().executar("male", "Casual", temperatura_simulada=12.34)
    assert r["temperatura"] == 12.3 and r["simulado"] is True
    assert r["categoria_clima"] == "Frio (IA · Simulado)"
    assert r["look"] == {"cima": "Camiseta Básica", "baixo": "Jeans Reto", "casaco": None, "pes": "Calçado Ideal"}
    assert r["imagens"] == {"cima": "img://Camiseta Básica", "baixo": "img://Jeans Reto", "casaco": None, "pes": "img://pes"}


def test_foto_e_escolhida_pelo_estilo_do_look():
    imagens = ImagensFalsas()
    RecomendarLook(EstilistaFalso(), ClimaFalso(), imagens, "Curitiba", 22.0).executar("female", "Boho", 20)
    assert imagens.estilos == ["Boho", "Boho", "Boho"]


def test_recomendacao_usa_clima_real():
    r = recomendador(ClimaFalso(temperatura=5)).executar("female", "Formal", local="Recife")
    assert (r["temperatura"], r["simulado"], r["origem_clima"]) == (5, False, "Clima real (Recife)")


def test_sem_clima_usa_temperatura_padrao():
    assert recomendador(ClimaFalso(temperatura=None)).executar("unisex", "Casual")["temperatura"] == 22.0


def test_clima_real_extremo_fica_na_faixa_do_modelo():
    estilista = EstilistaFalso()
    recomendador(ClimaFalso(temperatura=58), estilista).executar("male", "Casual")
    assert estilista.cenarios[-1].temperatura == 50


def test_recomendacao_com_genero_invalido():
    with pytest.raises(CenarioInvalido):
        recomendador().executar("alien", "Casual")


def test_registrar_voto_salva_e_agenda_retreino():
    votos, retreino = VotosEmMemoria(), RetreinoEspiao()
    resultado = RegistrarVoto(votos, retreino).executar(
        12, "female", "Casual", {"cima": "Suéter", "baixo": "Jeans Reto", "casaco": "Moletom Hoodie"}, 1)
    assert resultado == {"total": 1, "gostei": 1, "nao_gostei": 0}
    assert retreino.chamadas == 1 and ResumirVotos(votos).executar()["total"] == 1


def test_voto_invalido_nao_salva_nem_retreina():
    votos, retreino = VotosEmMemoria(), RetreinoEspiao()
    with pytest.raises(VotoInvalido):
        RegistrarVoto(votos, retreino).executar(40, "male", "Casual", {"cima": "Suéter"}, 1)
    assert votos.votos == [] and retreino.chamadas == 0


def test_clima_sem_chave():
    with pytest.raises(ClimaIndisponivel, match="API_KEY"):
        ConsultarClima(ClimaFalso(configurado=False)).executar()


def test_treinar_usa_votos_e_salva_o_modelo():
    class TreinadorEspiao:
        def treinar(self, preferencias):
            self.preferencias = preferencias
            return "modelo"

        def validar(self, modelo):
            return 1.0, []

    class Repo:
        def salvar(self, modelo):
            self.salvo = modelo

    votos, treinador, repo = VotosEmMemoria(), TreinadorEspiao(), Repo()
    RegistrarVoto(votos, RetreinoEspiao()).executar(30, "male", "Verao", {"cima": "Regata Sport", "baixo": "Bermuda"}, 1)
    relatorio = TreinarEstilista(votos, treinador, repo).executar()
    assert relatorio.votos_usados == 1 and repo.salvo == "modelo"
    assert treinador.preferencias[("Verao", "male", "Q", "cima", "Regata Sport")] == 1
