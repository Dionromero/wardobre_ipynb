"""Treina as árvores com o catálogo + votos dos usuários e salva em models/estilista_arvore.joblib.

Uso (a partir da pasta BACKEND):
    python scripts/treinar_modelo.py
    python scripts/treinar_modelo.py --sem-votos   # só o catálogo (ignora data/feedback.csv)
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import config  # noqa: E402
from app.container import montar_container  # noqa: E402
from app.infraestrutura.ml.treino import N_EXEMPLOS  # noqa: E402
from app.dominio.vestuario import TEMP_MAX, TEMP_MIN  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sem-votos", action="store_true", help="Treina só com o catálogo, sem os votos dos usuários")
    args = parser.parse_args()

    caso_de_uso = montar_container().treinar_estilista
    caso_de_uso.usar_votos = not args.sem_votos

    print(f"🌳 Treinando as árvores com {N_EXEMPLOS} exemplos...")
    relatorio = caso_de_uso.executar()
    print(f" Votos de usuários incorporados: {relatorio.votos_usados}")
    print(f" Looks válidos em todos os cenários ({TEMP_MIN}°C a {TEMP_MAX}°C x gêneros x estilos): "
          f"{relatorio.taxa_looks_validos * 100:.1f}%")
    for falha in relatorio.falhas[:10]:
        print(f"   ⚠ {falha}")
    print(f" Árvores salvas em {config.MODEL_PATH}")


if __name__ == "__main__":
    main()
