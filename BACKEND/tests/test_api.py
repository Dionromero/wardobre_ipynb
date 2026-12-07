"""API HTTP de ponta a ponta, com o modelo real e dublês só para o mundo externo."""
import pytest

from app import create_app
from app.container import montar_container
from tests.conftest import ClimaFalso, ImagensFalsas, VotosEmMemoria


@pytest.fixture
def cliente(modelo_treinado, tmp_path):
    container = montar_container(clima=ClimaFalso(configurado=False), imagens=ImagensFalsas(), votos=VotosEmMemoria(),
                                 caminho_modelo=tmp_path / "modelo.joblib", retreino_automatico=False)
    container.estilista.substituir(modelo_treinado)
    return create_app(container).test_client()


def test_recomendar(cliente):
    r = cliente.get("/recomendar/?temp=12&genero=female&estilo=Casual")
    dados = r.get_json()
    assert r.status_code == 200 and dados["categoria_clima"] == "Frio (IA · Simulado)"
    assert set(dados["explicacao"]) == {"cima", "baixo", "casaco"}


def test_recomendar_aceita_virgula_decimal(cliente):
    assert cliente.get("/recomendar/?temp=14,5&genero=male&estilo=Boho").get_json()["temperatura"] == 14.5


@pytest.mark.parametrize("consulta", [
    "temp=abc", "temp=99", "temp=-999", "temp=nan", "temp=inf", "genero=alien", "estilo=Cyberpunk",
    "temp=<script>alert(1)</script>", "temp=10' OR '1'='1",
])
def test_recomendar_rejeita_entrada_invalida(cliente, consulta):
    r = cliente.get(f"/recomendar/?{consulta}")
    assert r.status_code == 400 and r.get_json()["status"] == "error"


def test_votar_e_resumir(cliente):
    look = cliente.get("/recomendar/?temp=30&genero=male&estilo=Verao").get_json()["look"]
    r = cliente.post("/api/feedback/", json={"temperatura": 30, "genero": "male", "estilo": "Verao",
                                            "look": {k: look[k] for k in ("cima", "baixo", "casaco")}, "voto": 1})
    assert r.status_code == 201 and r.get_json()["votos"]["total"] == 1
    assert cliente.get("/api/feedback/").get_json() == {"total": 1, "gostei": 1, "nao_gostei": 0}


@pytest.mark.parametrize("corpo", [
    None, [], {"temperatura": "x"}, {"temperatura": 20, "genero": "male", "estilo": "Casual", "look": {}, "voto": 5},
    {"temperatura": 20, "genero": "male", "estilo": "Casual", "look": "abc", "voto": 1},
    {"temperatura": 20, "genero": "male", "estilo": "Casual", "voto": 1,
     "look": {"cima": "<script>", "baixo": "Jeans Reto", "casaco": "Nada"}},
])
def test_voto_invalido(cliente, corpo):
    r = cliente.post("/api/feedback/", json=corpo) if corpo is not None else cliente.post("/api/feedback/")
    assert r.status_code == 400


def test_clima_sem_chave_responde_503(cliente):
    r = cliente.get("/api/clima/")
    assert r.status_code == 503 and "API_KEY" in r.get_json()["error"]


def test_cadastrar_e_listar_roupas(cliente):
    r = cliente.post("/api/clothes/", json={"name": "Jaqueta", "image_path": "http://x/y.png", "tags": ["inverno"]})
    assert r.status_code == 201
    assert cliente.get("/api/clothes/").get_json() == [
        {"id": 1, "name": "Jaqueta", "image_path": "http://x/y.png", "tags": ["inverno"]}]


def test_rota_de_fotos_serve_o_cache_e_bloqueia_fuga_de_pasta(cliente, tmp_path, monkeypatch):
    from app import config

    (tmp_path / "saia").mkdir()
    (tmp_path / "saia" / "women_1.jpg").write_bytes(b"\xff\xd8jpg")
    monkeypatch.setattr(config, "FOTOS_DIR", tmp_path)
    r = cliente.get("/fotos/saia/women_1.jpg")
    assert r.status_code == 200 and r.data == b"\xff\xd8jpg"
    assert cliente.get("/fotos/../.env").status_code == 404
    assert cliente.get("/fotos/nao/existe.jpg").status_code == 404
