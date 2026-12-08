"""Regras de negócio puras: rodam sem Flask, scikit-learn, rede ou disco."""
import pytest

from app.dominio.erros import CenarioInvalido, VotoInvalido
from app.dominio.feedback import Voto, resumo, saldo_por_peca
from app.dominio.vestuario import (
    CATALOGO, ESTILOS, GENEROS, NADA, PECAS_POR_PARTE, Cenario, FaixaClima, Look, cobertura_catalogo,
    peca_valida, pecas_validas,
)


@pytest.mark.parametrize("temp, faixa", [
    (-20, FaixaClima.MUITO_FRIO), (9.9, FaixaClima.MUITO_FRIO), (10, FaixaClima.FRIO), (14.9, FaixaClima.FRIO),
    (15, FaixaClima.AMENO), (21.9, FaixaClima.AMENO), (22, FaixaClima.QUENTE), (50, FaixaClima.QUENTE),
])
def test_faixa_de_clima_pelos_limites(temp, faixa):
    assert FaixaClima.da_temperatura(temp) is faixa


def test_faixa_de_clima_grava_codigo_curto():
    assert FaixaClima.MUITO_FRIO == "MF" and f"{FaixaClima.QUENTE}" == "Q"


@pytest.mark.parametrize("temp, genero, estilo", [
    (20, "alien", "Casual"), (20, "male", "Cyberpunk"), (51, "male", "Casual"), (-21, "male", "Casual"),
    (float("nan"), "male", "Casual"), (float("inf"), "male", "Casual"),
])
def test_cenario_invalido_nao_existe(temp, genero, estilo):
    with pytest.raises(CenarioInvalido):
        Cenario(temp, genero, estilo)


def test_catalogo_cobre_todos_os_estilos_generos_e_climas():
    assert cobertura_catalogo() == []


FEMININAS = {nome for nome, p in CATALOGO.items() if p.generos == ("F",)}


def test_catalogo_tem_pecas_femininas_e_unissex():
    assert {"Saia Mídi", "Minissaia", "Blusa de Seda", "Top Cropped"} <= FEMININAS
    assert {"Camisa Social", "Calça Social", "Jeans Reto", "Blazer"}.isdisjoint(FEMININAS)


@pytest.mark.parametrize("estilo", ESTILOS)
@pytest.mark.parametrize("temp", [-5, 12, 18, 30])
def test_masculino_nunca_tem_peca_feminina_entre_as_validas(estilo, temp):
    validas = pecas_validas(Cenario(temp, "male", estilo))
    assert FEMININAS.isdisjoint(p for parte in ("cima", "baixo", "casaco") for p in validas[parte])


def test_unissex_pode_receber_qualquer_peca():
    assert "Saia Mídi" in pecas_validas(Cenario(25, "unisex", "Formal"))["baixo"]
    assert "Saia Mídi" in pecas_validas(Cenario(25, "female", "Formal"))["baixo"]


def test_toda_peca_tem_tecido_aquecimento_e_formalidade():
    for p in CATALOGO.values():
        assert p.tecido and 1 <= p.aquecimento <= 5 and 1 <= p.formalidade <= 5, p.nome


def test_pecas_por_parte_casaco_aceita_nada():
    assert PECAS_POR_PARTE["casaco"][0] == NADA
    assert NADA not in PECAS_POR_PARTE["cima"]


def test_pecas_validas_respeitam_estilo_e_clima():
    validas = pecas_validas(Cenario(0, "female", "Formal"))
    assert "Calça Social" in validas["baixo"]
    assert "Sobretudo" in validas["casaco"]
    assert "Short Esportivo" not in validas["baixo"]


def test_no_calor_nao_ha_casaco_e_nada_e_valido():
    validas = pecas_validas(Cenario(35, "male", "Casual"))
    assert validas["casaco"] == []
    assert peca_valida(validas, "casaco", NADA)


def test_peca_de_muito_frio_serve_no_frio():
    assert "Calça Grossa" in pecas_validas(Cenario(12, "male", "Inverno"))["baixo"]


def test_look_usa_nada_para_ausencia_de_casaco():
    assert Look("Suéter", "Jeans Reto").peca("casaco") == NADA


def test_voto_valido_guarda_cenario_e_look():
    voto = Voto.registrar(Cenario(12, "female", "Casual"),
                          {"cima": "Suéter", "baixo": "Jeans Reto", "casaco": "Moletom Hoodie"}, 1)
    assert (voto.clima, voto.casaco, voto.gostou) == ("F", "Moletom Hoodie", True)


def test_voto_com_valor_errado_e_rejeitado():
    with pytest.raises(VotoInvalido, match="1 \\(gostei\\)"):
        Voto.registrar(Cenario(12, "female", "Casual"), {}, 5)


def test_voto_com_peca_fora_do_catalogo_e_rejeitado():
    with pytest.raises(VotoInvalido, match="Suéter"):
        Voto.registrar(Cenario(40, "female", "Casual"), {"cima": "Suéter", "baixo": "Short Jeans"}, 1)


def test_saldo_e_resumo_dos_votos():
    cen = Cenario(30, "male", "Verao")
    look = {"cima": "Regata Sport", "baixo": "Bermuda"}
    votos = [Voto.registrar(cen, look, 1), Voto.registrar(cen, look, 1), Voto.registrar(cen, look, -1)]
    assert saldo_por_peca(votos)[("Verao", "male", "Q", "cima", "Regata Sport")] == 1
    assert resumo(votos) == {"total": 3, "gostei": 2, "nao_gostei": 1}


def test_constantes_do_dominio():
    assert len(ESTILOS) == 14 and GENEROS == ("male", "female", "unisex")
