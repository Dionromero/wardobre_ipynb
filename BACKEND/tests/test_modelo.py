"""O modelo real (árvores do scikit-learn): respeita o catálogo, aprende o estilismo e aprende com votos."""
import numpy as np

from app.dominio.feedback import Voto, saldo_por_peca
from app.dominio.vestuario import CATALOGO, Cenario, pecas_validas
from app.infraestrutura.ml.arvores import FEATURES_POR_PARTE, preparar_dados_entrada
from app.infraestrutura.ml.treino import (
    TreinadorArvores,
    concordancia_com_estilista,
    todos_os_cenarios,
    validar_todos_cenarios,
)


def test_modelo_gera_100_por_cento_de_looks_validos(modelo_treinado):
    taxa, falhas = validar_todos_cenarios(modelo_treinado)
    assert taxa == 1.0 and falhas == []


def test_masculino_nunca_recebe_peca_feminina(modelo_treinado):
    """Em todos os cenários masculinos. As árvores sozinhas já quase nunca erram; a trava do catálogo zera."""
    femininas = {nome for nome, p in CATALOGO.items() if p.generos == ("F",)}
    masculinos = [c for c in todos_os_cenarios() if c[1] == "male"]
    X = np.vstack([preparar_dados_entrada(*c)[0] for c in masculinos])

    final = modelo_treinado.predict(X)
    assert {str(p) for nomes in final.values() for p in nomes}.isdisjoint(femininas)

    sem_trava = {}
    for parte, arvore in modelo_treinado.arvores.items():
        sem_trava[parte] = arvore.predict(modelo_treinado.entrada_da_parte(X, parte, sem_trava))
    erros = sum(str(p) in femininas for nomes in sem_trava.values() for p in nomes)
    assert erros / (3 * len(masculinos)) < 0.005


def test_modelo_aprende_o_estilismo(modelo_treinado):
    """Na grande maioria dos cenários, as árvores escolhem o mesmo look que as regras de estilismo."""
    taxa_look, por_parte = concordancia_com_estilista(modelo_treinado)
    assert taxa_look >= 0.8
    assert all(taxa >= 0.9 for taxa in por_parte.values())


def test_explicacao_termina_em_pergunta_legivel(modelo_treinado):
    explicacao = modelo_treinado.explicar(Cenario(12, "female", "Formal"))
    assert set(explicacao) == {"cima", "baixo", "casaco"}
    assert all(passo.startswith(("temperatura", "estilo", "genero")) for passo in explicacao["cima"])
    inicios = ("temperatura", "estilo", "genero", "parte de cima", "parte de baixo")
    assert all(passo.startswith(inicios) for parte in ("baixo", "casaco") for passo in explicacao[parte])


def test_cadeia_usa_as_pecas_ja_escolhidas(modelo_treinado):
    """A árvore do casaco recebe (e usa) as características da parte de cima e da de baixo."""
    for parte in ("cima", "baixo", "casaco"):
        assert modelo_treinado.arvores[parte].n_features_in_ == len(FEATURES_POR_PARTE[parte])
    importancias = dict(zip(FEATURES_POR_PARTE["casaco"], modelo_treinado.arvores["casaco"].feature_importances_))
    assert any(imp > 0 for nome, imp in importancias.items() if nome.startswith(("cima_", "baixo_")))


def test_votos_mudam_a_escolha_dentro_do_catalogo(modelo_treinado):
    cenario = Cenario(12, "female", "Casual")
    antes = modelo_treinado.prever(cenario)
    alvo = next(c for c in pecas_validas(cenario)["casaco"] if c != antes.casaco)
    votos = [Voto.registrar(cenario, {"cima": antes.cima, "baixo": antes.baixo, "casaco": alvo}, 1) for _ in range(5)]

    novo = TreinadorArvores().treinar(saldo_por_peca(votos))
    assert novo.prever(cenario).casaco == alvo
    assert validar_todos_cenarios(novo)[0] == 1.0
