"""O modelo real (árvores do scikit-learn): sempre respeita o catálogo e aprende com votos."""
from app.dominio.feedback import Voto, saldo_por_peca
from app.dominio.vestuario import Cenario, pecas_validas
from app.infraestrutura.ml.treino import TreinadorArvores, validar_todos_cenarios


def test_modelo_gera_100_por_cento_de_looks_validos(modelo_treinado):
    taxa, falhas = validar_todos_cenarios(modelo_treinado)
    assert taxa == 1.0 and falhas == []


def test_explicacao_termina_em_pergunta_legivel(modelo_treinado):
    explicacao = modelo_treinado.explicar(Cenario(12, "female", "Formal"))
    assert set(explicacao) == {"cima", "baixo", "casaco"}
    assert all(passo.startswith(("temperatura", "estilo", "genero")) for passo in explicacao["cima"])


def test_votos_mudam_a_escolha_dentro_do_catalogo(modelo_treinado):
    cenario = Cenario(12, "female", "Casual")
    antes = modelo_treinado.prever(cenario)
    alvo = next(c for c in pecas_validas(cenario)["casaco"] if c != antes.casaco)
    votos = [Voto.registrar(cenario, {"cima": antes.cima, "baixo": antes.baixo, "casaco": alvo}, 1) for _ in range(5)]

    novo = TreinadorArvores().treinar(saldo_por_peca(votos))
    assert novo.prever(cenario).casaco == alvo
    assert validar_todos_cenarios(novo)[0] == 1.0
