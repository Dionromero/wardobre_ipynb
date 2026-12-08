"""Gera material de apresentação das árvores de decisão do Wardrobe IA.

Para cada parte do look (cima, baixo, casaco) salva:
  - arvore_<parte>.png  → desenho dos primeiros níveis da árvore (as perguntas mais importantes)
  - regras_arvore.txt   → a árvore COMPLETA em texto ("se ... então ...")
  - exemplos_decisao.txt → o caminho de perguntas que a árvore fez em alguns cenários de exemplo

Uso (a partir da pasta BACKEND):
    python scripts/visualizar_arvore.py
    python scripts/visualizar_arvore.py --saida /outra/pasta
"""
import argparse
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from sklearn.tree import export_text, plot_tree  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import EVIDENCIAS_DIR  # noqa: E402
from app.container import montar_container  # noqa: E402
from app.dominio.vestuario import Cenario  # noqa: E402
from app.infraestrutura.ml.arvores import FEATURES_POR_PARTE, preparar_dados_entrada  # noqa: E402


NIVEIS_NO_DESENHO = 3  # a árvore inteira tem dezenas de folhas; o desenho mostra só o topo

EXEMPLOS = [
    (12, "female", "Formal"),
    (30, "male", "Streetwear"),
    (-5, "unisex", "Inverno"),
    (25, "female", "Boho"),
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--saida", default=str(EVIDENCIAS_DIR), help="Pasta de saída (padrão: evidencias_testes/)")
    saida = parser.parse_args().saida
    os.makedirs(saida, exist_ok=True)

    modelo = montar_container().estilista.obter()  # carrega models/estilista_arvore.joblib (ou treina se não existir)
    textos = []

    for parte, arvore in modelo.arvores.items():
        n_folhas = arvore.get_n_leaves()
        fig, ax = plt.subplots(figsize=(22, 10))
        caixas = plot_tree(
            arvore,
            max_depth=NIVEIS_NO_DESENHO,
            feature_names=FEATURES_POR_PARTE[parte],
            class_names=[str(c) for c in arvore.classes_],
            filled=True,
            rounded=True,
            impurity=False,
            proportion=True,
            fontsize=11,
            ax=ax,
        )
        # Remove a linha "value = [...]" (lista de proporções de dezenas de peças): polui o slide.
        for caixa in caixas:
            linhas = [ln for ln in caixa.get_text().split("\n") if not ln.startswith(("value", "0.", "1.0"))]
            caixa.set_text("\n".join(linhas))
        ax.set_title(
            f"Árvore de Decisão — {parte.capitalize()} "
            f"— primeiros {NIVEIS_NO_DESENHO} níveis de {arvore.get_depth()} ({n_folhas} folhas no total)",
            fontsize=14,
            fontweight="bold",
        )
        caminho_png = os.path.join(saida, f"arvore_{parte}.png")
        fig.savefig(caminho_png, dpi=130, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        print(f" Figura salva: {caminho_png}")

        regras = export_text(arvore, feature_names=FEATURES_POR_PARTE[parte], decimals=1)
        textos.append(f"{'=' * 60}\nÁRVORE: {parte.upper()}\n{'=' * 60}\n{regras}")

    caminho_txt = os.path.join(saida, "regras_arvore.txt")
    with open(caminho_txt, "w", encoding="utf-8") as f:
        f.write(
            "Como ler: cada linha '|---' é uma pergunta. 'estilo_Formal <= 0.5' significa 'o estilo NÃO é Formal'\n"
            "(colunas one-hot valem 0 ou 1). 'cima_formalidade' e parecidas são características da peça já escolhida\n"
            "(as árvores são encadeadas: a de baixo vê a de cima, a do casaco vê as duas).\n"
            "'class:' é a peça mais provável naquela folha; a escolhida é a mais provável que o catálogo permite.\n\n"
            + "\n".join(textos)
        )
    print(f" Regras salvas: {caminho_txt}")

    linhas = []
    for temp, gen, est in EXEMPLOS:
        previsto = modelo.predict(preparar_dados_entrada(temp, gen, est))
        linhas.append(f"Cenário: {temp}°C | gênero={gen} | estilo={est}")
        for parte, passos in modelo.explicar(Cenario(temp, gen, est)).items():
            linhas.append(f"  {parte:>6}: {' -> '.join(passos)}  ==> {previsto[parte][0]}")
        linhas.append("")
    caminho_ex = os.path.join(saida, "exemplos_decisao.txt")
    with open(caminho_ex, "w", encoding="utf-8") as f:
        f.write("\n".join(linhas))
    print(f" Exemplos salvos: {caminho_ex}\n")
    print("\n".join(linhas))


if __name__ == "__main__":
    main()
