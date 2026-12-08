"""Regras de estilismo: o que faz um look ser melhor que outro, entre os válidos."""
import pytest

from app.dominio.vestuario import CATALOGO, Cenario, Look, melhor_look, pontuar_look
from app.dominio.vestuario.estilismo import aquecimento_ideal


def test_aquecimento_ideal_cai_com_a_temperatura():
    assert aquecimento_ideal(35, "cima") == 1 and aquecimento_ideal(-5, "cima") == 5
    assert aquecimento_ideal(21, "casaco") == 1 and aquecimento_ideal(-5, "casaco") == 5
    assert aquecimento_ideal(10, "baixo") > aquecimento_ideal(20, "baixo")


@pytest.mark.parametrize("genero", ["male", "female", "unisex"])
def test_tecido_fresco_no_calor_e_quente_no_frio(genero):
    calor = melhor_look(Cenario(38, genero, "Verao"))
    frio = melhor_look(Cenario(-5, genero, "Inverno"))
    assert all(CATALOGO[p].aquecimento <= 2 for p in (calor.cima, calor.baixo)) and calor.casaco is None
    assert all(CATALOGO[p].aquecimento >= 4 for p in (frio.cima, frio.baixo, frio.casaco))


def test_formal_monta_look_social_coerente():
    look = melhor_look(Cenario(18, "male", "Formal"))
    assert all(CATALOGO[p].formalidade >= 4 for p in (look.cima, look.baixo, look.casaco))


def test_misturar_social_com_esportivo_perde_pontos():
    cenario = Cenario(18, "male", "Preppy")
    coerente = Look("Camisa Polo", "Calça Chino", "Blazer")
    misturado = Look("Camisa Polo", "Calça Chino", "Moletom Hoodie")  # hoodie nem é Preppy: só para comparar
    assert pontuar_look(cenario, coerente) > pontuar_look(cenario, misturado)


def test_jeans_com_jeans_com_jeans_perde_pontos():
    cenario = Cenario(14, "male", "Casual")
    tres_jeans = Look("Camisa Jeans", "Jeans Reto", "Jaqueta Jeans")
    um_jeans = Look("Camisa Jeans", "Calça Jogger", "Jaqueta Jeans")
    assert pontuar_look(cenario, um_jeans) > pontuar_look(cenario, tres_jeans)
    assert melhor_look(cenario) != tres_jeans


def test_unissex_prefere_peca_sem_genero():
    cenario = Cenario(17, "unisex", "Y2K")
    assert all(CATALOGO[p].unissex for p in (melhor_look(cenario).cima, melhor_look(cenario).baixo))


def test_votos_somam_pontos_a_peca():
    cenario = Cenario(14, "male", "Casual")
    look = Look("Camisa Jeans", "Calça Jogger", "Jaqueta Bomber")
    votos = {("Casual", "male", "F", "casaco", "Jaqueta Bomber"): 2}
    assert pontuar_look(cenario, look, votos) > pontuar_look(cenario, look)
