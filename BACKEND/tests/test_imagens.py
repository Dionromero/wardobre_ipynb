"""Fotos das peças: mapeamento para o dataset e cache local (sem rede)."""
import json

import pytest

from app.dominio.vestuario import CATALOGO, ESTILOS, PECAS_POR_PARTE
from app.infraestrutura.imagens.cache_local import ImagensCacheLocal
from app.infraestrutura.imagens.categorias import BUSCA_POR_PECA, CATEGORIAS_DO_DATASET
from app.infraestrutura.imagens.visual import TRACOS, VISUAL_DO_ESTILO, afinidade, combina, estilos_da_foto, tracos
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
    ("Jaqueta de Couro", "satin baseball jacket with imitation leather sleeves", True, True),  # só a manga
    ("Jaqueta de Couro", "light beige biker jacket in a textured weave", True, True),          # não é couro
    ("Jaqueta de Couro", "black biker jacket in imitation leather", True, False),
])
def test_palavras_chave_da_descricao(peca, descricao, corresponde, excluida):
    busca = BUSCA_POR_PECA[peca]
    assert busca.descricao_corresponde(descricao) is corresponde
    assert busca.descricao_excluida(descricao) is excluida


def test_todo_estilo_tem_regra_visual():
    assert set(VISUAL_DO_ESTILO) == set(ESTILOS)
    usados = {t for v in VISUAL_DO_ESTILO.values() for t in v.preferir | v.evitar}
    assert usados <= set(TRACOS) | {"liso"}


SAIA_BABADOS = ("all over pattern light yellow flared calf-length skirt in patterned crinkled chiffon "
                "with several layers of ruffles")
SAIA_CREPE = "solid dark red flared calf-length skirt in viscose crepe with a concealed zip at the waist"


@pytest.mark.parametrize("descricao, estilo, esperado", [
    (SAIA_BABADOS, "Formal", False),       # o caso que apareceu no look feminino formal
    (SAIA_BABADOS, "Minimalista", False),
    (SAIA_BABADOS, "Vintage", True),       # a mesma saia combina com o Vintage
    (SAIA_CREPE, "Formal", True),
    ("solid black leather biker jacket with concealed press-studs", "Grunge", True),  # press-stud não é tacha
    ("placement print black t-shirt with studs", "Formal", False),
    ("denim black 5-pocket jeans in ripped denim", "Minimalista", False),
    ("solid black sports tights in fast-drying functional fabric", "Esportivo", True),
    ("solid black sports tights in fast-drying functional fabric", "Formal", False),
    ("solid beige trousers in linen with lace-up details", "Minimalista", True),     # lace-up não é renda
    ("solid black jacket in sequinned mesh", "Glam", True),
    ("solid black jacket in sequinned mesh", "Casual", False),
    ("solid grey jumper in a chunky wool knit", "Verao", False),
])
def test_foto_combina_com_o_estilo(descricao, estilo, esperado):
    assert combina(descricao, estilo) is esperado


def test_afinidade_mede_a_cara_do_estilo():
    assert tracos(SAIA_CREPE) == {"liso", "alfaiataria"}
    assert afinidade(SAIA_CREPE, "Formal") == 2 > afinidade("solid black skirt in jersey", "Formal") == 1
    assert combina(SAIA_CREPE, "Estilo Inexistente") and afinidade(SAIA_CREPE, "Estilo Inexistente") == 0


def test_foto_lisa_fica_de_fora_do_estilo_que_tem_foto_com_a_cara_dele():
    saia_renda = "all over pattern dark blue calf-length skirt in printed lace"
    estilos = ("Formal", "Vintage", "Minimalista")
    grupo = [SAIA_CREPE, saia_renda]
    assert estilos_da_foto(SAIA_CREPE, estilos, grupo) == ["Formal", "Minimalista"]
    assert estilos_da_foto(saia_renda, estilos, grupo) == ["Vintage"]
    # Sem foto com a cara do Vintage no grupo, a lisa serve: não destoa.
    assert estilos_da_foto(SAIA_CREPE, estilos, [SAIA_CREPE]) == ["Formal", "Vintage", "Minimalista"]


@pytest.fixture
def cache(tmp_path):
    (tmp_path / "saia").mkdir()
    for nome in ("women_1.jpg", "women_2.jpg"):
        (tmp_path / "saia" / nome).write_bytes(b"jpg")
    (tmp_path / "social").mkdir()
    (tmp_path / "social" / "men_1.jpg").write_bytes(b"jpg")
    (tmp_path / "midi").mkdir()
    for nome in ("women_1.jpg", "women_2.jpg", "men_1.jpg"):
        (tmp_path / "midi" / nome).write_bytes(b"jpg")
    (tmp_path / "chino").mkdir()
    for nome in ("men_1.jpg", "women_1.jpg"):
        (tmp_path / "chino" / nome).write_bytes(b"jpg")
    (tmp_path / "indice.json").write_text(json.dumps({
        "Saia Plissada": {"women": ["saia/women_1.jpg", "saia/women_2.jpg"], "men": []},  # formato antigo
        "Calça Social": {"men": ["social/men_1.jpg"], "women": []},
        "Saia Mídi": {"women": [{"arquivo": "midi/women_1.jpg", "estilos": ["Vintage"]},
                                {"arquivo": "midi/women_2.jpg", "estilos": ["Formal", "Minimalista"]}],
                      "men": [{"arquivo": "midi/men_1.jpg", "estilos": ["Formal"]}]},
        "Calça Chino": {"men": [{"arquivo": "chino/men_1.jpg", "estilos": []}],
                        "women": [{"arquivo": "chino/women_1.jpg", "estilos": ["Formal"]}]},
        "Blazer": {"men": ["blazer/apagado.jpg"]},  # arquivo não existe mais
    }))
    return ImagensCacheLocal(tmp_path, reserva=ImagensFalsas())


def test_cache_devolve_url_local(cache):
    assert cache.buscar("Saia Plissada", "female") in {"/fotos/saia/women_1.jpg", "/fotos/saia/women_2.jpg"}


def test_cache_nao_usa_foto_feminina_de_peca_feminina_no_masculino(cache):
    assert cache.buscar("Saia Plissada", "male") == "img://Saia Plissada"  # cai na reserva


def test_cache_usa_foto_de_outro_genero_so_para_peca_unissex(cache):
    assert cache.buscar("Calça Social", "female") == "/fotos/social/men_1.jpg"


def test_cache_unissex_usa_foto_de_qualquer_genero(cache):
    assert cache.buscar("Saia Plissada", "unisex").startswith("/fotos/saia/women_")


def test_cache_escolhe_a_foto_que_combina_com_o_estilo(cache):
    assert {cache.buscar("Saia Mídi", "female", "Formal") for _ in range(20)} == {"/fotos/midi/women_2.jpg"}
    assert {cache.buscar("Saia Mídi", "female", "Vintage") for _ in range(20)} == {"/fotos/midi/women_1.jpg"}


def test_cache_sem_foto_do_estilo_usa_qualquer_uma_do_genero(cache):
    assert cache.buscar("Saia Mídi", "female", "Glam") in {"/fotos/midi/women_1.jpg", "/fotos/midi/women_2.jpg"}


def test_cache_genero_pesa_mais_que_o_estilo(cache):
    # A foto masculina não combina com o Formal e a feminina sim, mas o look é masculino.
    assert cache.buscar("Calça Chino", "male", "Formal") == "/fotos/chino/men_1.jpg"
    assert cache.buscar("Calça Chino", "unisex", "Formal") == "/fotos/chino/women_1.jpg"


def test_cache_indice_antigo_vale_para_qualquer_estilo(cache):
    assert cache.buscar("Saia Plissada", "female", "Preppy").startswith("/fotos/saia/women_")


def test_cache_cai_na_reserva_sem_foto(cache):
    assert cache.buscar("Jaqueta Bomber", "male") == "img://Jaqueta Bomber"
    assert cache.buscar("Blazer", "male") == "img://Blazer"


def test_cache_sem_peca(cache):
    assert cache.buscar(None, "male") is None and cache.buscar("Nada", "male") is None


def test_cache_inexistente_usa_reserva(tmp_path):
    assert ImagensCacheLocal(tmp_path / "nao-existe", reserva=ImagensFalsas()).buscar("Blazer", "male") == "img://Blazer"
