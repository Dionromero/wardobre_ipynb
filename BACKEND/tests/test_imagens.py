"""Fotos das peças: mapeamento para o dataset e cache local (sem rede)."""
import json

import pytest

from app.dominio.vestuario import CATALOGO, PECAS_POR_PARTE
from app.infraestrutura.imagens.cache_local import ImagensCacheLocal
from app.infraestrutura.imagens.categorias import BUSCA_POR_PECA, CATEGORIAS_DO_DATASET
from tests.conftest import ImagensFalsas


def test_toda_peca_do_look_tem_busca_de_foto():
    pecas = {p for parte in ("cima", "baixo", "casaco") for p in PECAS_POR_PARTE[parte]} - {"Nada"}
    assert pecas - set(BUSCA_POR_PECA) == set()
    assert set(BUSCA_POR_PECA) <= set(CATALOGO)


def test_categorias_existem_no_dataset():
    assert {b.categoria for b in BUSCA_POR_PECA.values()} <= CATEGORIAS_DO_DATASET


@pytest.mark.parametrize("peca, descricao, corresponde, excluida", [
    ("Saia Plissada", "short pleated skirt in woven fabric", True, False),
    ("Top de Brilho", "fitted top in sequinned mesh", True, False),
    ("Blusa de Seda", "calf-length dress in satin", True, True),  # rótulo errado no dataset: é vestido
    ("Jeans Reto", "5-pocket straight jeans", True, False),
    ("Jeans Reto", "denim shorts with ripped details", False, True),
    ("Camiseta Básica", "stop sign print top", False, False),       # "top" não casa dentro de "stop"
    ("Jaqueta de Pelo", "solid red short coat in soft faux fur with notch lapels", True, False),
    ("Jaqueta de Pelo", "grey wool coat with a detachable faux fur collar", False, False),  # só a gola é de pelo
    ("Calça Jogger", "black joggers with a wide panel at the top", True, True),           # linha de gestante
    ("Calça Jogger", "black trousers with an elasticated drawstring waist", False, True), # não diz "jogger"
])
def test_palavras_chave_da_descricao(peca, descricao, corresponde, excluida):
    busca = BUSCA_POR_PECA[peca]
    assert busca.descricao_corresponde(descricao) is corresponde
    assert busca.descricao_excluida(descricao) is excluida


@pytest.fixture
def cache(tmp_path):
    (tmp_path / "saia").mkdir()
    for nome in ("women_1.jpg", "women_2.jpg"):
        (tmp_path / "saia" / nome).write_bytes(b"jpg")
    (tmp_path / "indice.json").write_text(json.dumps({
        "Saia Plissada": {"women": ["saia/women_1.jpg", "saia/women_2.jpg"], "men": []},
        "Blazer": {"men": ["blazer/apagado.jpg"]},  # arquivo não existe mais
    }))
    return ImagensCacheLocal(tmp_path, reserva=ImagensFalsas())


def test_cache_devolve_url_local(cache):
    assert cache.buscar("Saia Plissada", "female") in {"/fotos/saia/women_1.jpg", "/fotos/saia/women_2.jpg"}


def test_cache_usa_outro_genero_quando_falta(cache):
    assert cache.buscar("Saia Plissada", "male").startswith("/fotos/saia/women_")


def test_cache_cai_na_reserva_sem_foto(cache):
    assert cache.buscar("Jaqueta Bomber", "male") == "img://Jaqueta Bomber"
    assert cache.buscar("Blazer", "male") == "img://Blazer"


def test_cache_sem_peca(cache):
    assert cache.buscar(None, "male") is None and cache.buscar("Nada", "male") is None


def test_cache_inexistente_usa_reserva(tmp_path):
    assert ImagensCacheLocal(tmp_path / "nao-existe", reserva=ImagensFalsas()).buscar("Blazer", "male") == "img://Blazer"
