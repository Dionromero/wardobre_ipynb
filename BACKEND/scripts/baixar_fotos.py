"""Monta o cache local de fotos das peças (BACKEND/data/fotos), a partir do dataset do Hugging Face.

Em vez de baixar o dataset inteiro (~5 GB, 20 mil fotos), o script:
  1. Lê só o texto de todas as linhas (categoria, gênero, descrição e link da foto) pela API
     pública datasets-server.huggingface.co, em páginas de 100, sem baixar imagens.
  2. Para cada peça do catálogo e cada gênero, escolhe as fotos cuja descrição corresponde
     à peça (ex.: "pleated" para Saia Plissada), usando app/infraestrutura/imagens/categorias.py.
  3. Baixa só essas fotos, reduz para 480 px de largura (JPEG) e grava o índice.

Uso (a partir da pasta BACKEND):
    python scripts/baixar_fotos.py                 # 4 fotos por peça e gênero (~15-25 MB)
    python scripts/baixar_fotos.py --por-peca 8
    python scripts/baixar_fotos.py --saida /outra/pasta
    python scripts/baixar_fotos.py --atualizar-indice   # relê o dataset (o índice fica salvo em data/.indice-dataset)
"""
import argparse
import io
import json
import os
import random
import re
import shutil
import sys
import time
import unicodedata
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import requests
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import config  # noqa: E402
from app.dominio.vestuario import CATALOGO  # noqa: E402
from app.infraestrutura.imagens.cache_local import NOME_INDICE  # noqa: E402
from app.infraestrutura.imagens.categorias import BUSCA_POR_PECA  # noqa: E402

DATASET = "deadprogram/clothes-with-class"
API_ROWS = "https://datasets-server.huggingface.co/rows"
PAGINA = 100
GENEROS = ("men", "women")
LARGURA = 480
TENTATIVAS = 8
# A API pública limita requisições (HTTP 429): o índice é lido com pouco paralelismo e fica salvo
# em disco, então uma nova execução continua de onde parou.
THREADS_INDICE = 2


def _get(url, **kwargs):
    """GET com novas tentativas (a API pública às vezes responde 429/5xx)."""
    for tentativa in range(TENTATIVAS):
        espera = min(60, 2 ** tentativa)
        try:
            resp = requests.get(url, timeout=60, **kwargs)
            if resp.status_code == 200:
                return resp
            erro = f"HTTP {resp.status_code}"
            if resp.headers.get("Retry-After", "").isdigit():
                espera = min(120, int(resp.headers["Retry-After"]))
        except requests.RequestException as e:
            erro = str(e)
        time.sleep(espera + random.random())
    raise RuntimeError(f"Falha ao acessar {url}: {erro}")


def _pagina(offset: int, pasta_cache: str) -> list[dict]:
    arquivo = os.path.join(pasta_cache, f"{offset:06d}.json")
    if os.path.exists(arquivo):
        with open(arquivo, encoding="utf-8") as f:
            return json.load(f)
    params = {"dataset": DATASET, "config": "default", "split": "train", "offset": offset, "length": PAGINA}
    linhas = _get(API_ROWS, params=params).json()["rows"]
    pagina = [
        {"indice": l["row_idx"], "categoria": l["row"]["clothing"], "genero": l["row"]["gender"],
         "descricao": l["row"]["description"], "src": l["row"]["image"]["src"]}
        for l in linhas
    ]
    with open(arquivo, "w", encoding="utf-8") as f:
        json.dump(pagina, f, ensure_ascii=False)
    return pagina


def indexar_dataset(pasta_cache: str) -> list[dict]:
    params = {"dataset": DATASET, "config": "default", "split": "train", "offset": 0, "length": 1}
    total = _get(API_ROWS, params=params).json()["num_rows_total"]
    offsets = range(0, total, PAGINA)
    os.makedirs(pasta_cache, exist_ok=True)
    print(f"1/3 Lendo o texto das {total} linhas do dataset ({len(offsets)} páginas)...")
    linhas = []
    with ThreadPoolExecutor(THREADS_INDICE) as pool:
        for i, pagina in enumerate(pool.map(lambda o: _pagina(o, pasta_cache), offsets), 1):
            linhas += pagina
            if i % 50 == 0 or i == len(offsets):
                print(f"    {i}/{len(offsets)} páginas")
    return linhas


def escolher_fotos(linhas: list[dict], por_peca: int, seed: int) -> dict[tuple[str, str], list[dict]]:
    """{(peça, gênero): [linhas escolhidas]}.

    Regras: só fotos cuja descrição corresponde à peça, das mais fortes para as mais fracas
    (ver BuscaFoto.forca). Se um gênero não tiver nenhuma, fica vazio e o app usa as do outro
    gênero. Só quando NENHUM gênero tem foto correspondente, usa fotos genéricas da categoria.
    Fotos repetidas no dataset (mesma descrição) e já usadas por outra peça são evitadas.
    """
    rng = random.Random(seed)
    por_categoria = defaultdict(list)
    for l in linhas:
        por_categoria[(l["categoria"], l["genero"])].append(l)

    usadas, escolhas = set(), {}
    for peca, busca in BUSCA_POR_PECA.items():
        candidatas = {}
        for genero in GENEROS:
            vistas, lista = set(), []
            for l in por_categoria[(busca.categoria, genero)]:
                if busca.descricao_excluida(l["descricao"]) or l["descricao"] in vistas:
                    continue
                vistas.add(l["descricao"])
                lista.append(l)
            rng.shuffle(lista)
            candidatas[genero] = lista

        algum_corresponde = any(busca.descricao_corresponde(l["descricao"]) for c in candidatas.values() for l in c)
        for genero, lista in candidatas.items():
            if algum_corresponde:
                lista = sorted((l for l in lista if busca.descricao_corresponde(l["descricao"])),
                               key=lambda l: busca.forca(l["descricao"]))  # sort estável: mantém o sorteio
            selecao = [l for l in lista if l["descricao"] not in usadas][:por_peca]
            for l in selecao:
                usadas.add(l["descricao"])
                l.setdefault("corresponde", {})[peca] = busca.descricao_corresponde(l["descricao"])
            escolhas[(peca, genero)] = selecao
    return escolhas


def _slug(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", sem_acento.lower()).strip("-")


def _baixar(tarefa) -> tuple[str, str, str | None]:
    peca, genero, linha, destino, relativo = tarefa
    try:
        img = Image.open(io.BytesIO(_get(linha["src"]).content)).convert("RGB")
        if img.width > LARGURA:
            img = img.resize((LARGURA, round(img.height * LARGURA / img.width)), Image.LANCZOS)
        img.save(destino, "JPEG", quality=82, optimize=True, progressive=True)
        return peca, genero, relativo
    except Exception as e:
        print(f"    ⚠ {peca} ({genero}): {e}")
        return peca, genero, None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--por-peca", type=int, default=4, help="Fotos por peça e gênero (padrão: 4)")
    parser.add_argument("--saida", default=str(config.FOTOS_DIR), help="Pasta do cache (padrão: data/fotos)")
    parser.add_argument("--threads", type=int, default=4, help="Downloads de fotos em paralelo")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--atualizar-indice", action="store_true", help="Relê o texto do dataset (ignora o índice salvo)")
    args = parser.parse_args()

    faltando = set(CATALOGO) - set(BUSCA_POR_PECA) - {p for p, peca in CATALOGO.items() if peca.parte == "corpo_inteiro"}
    if faltando:
        sys.exit(f"Peças sem regra de busca em categorias.py: {sorted(faltando)}")

    inicio = time.time()
    saida = os.path.abspath(args.saida)
    # Páginas já lidas ficam guardadas (~10 MB de texto): rodar de novo não precisa reler o dataset.
    pasta_cache = os.path.join(os.path.dirname(saida), ".indice-dataset")
    if args.atualizar_indice:
        shutil.rmtree(pasta_cache, ignore_errors=True)
    linhas = indexar_dataset(pasta_cache)
    escolhas = escolher_fotos(linhas, args.por_peca, args.seed)

    # Monta numa pasta temporária e só troca no fim: um download interrompido não estraga o cache atual.
    temporaria = saida + ".baixando"
    shutil.rmtree(temporaria, ignore_errors=True)
    tarefas, creditos = [], []
    for (peca, genero), selecao in escolhas.items():
        os.makedirs(os.path.join(temporaria, _slug(peca)), exist_ok=True)
        for n, linha in enumerate(selecao, 1):
            relativo = f"{_slug(peca)}/{genero}_{n}.jpg"
            tarefas.append((peca, genero, linha, os.path.join(temporaria, relativo), relativo))
            creditos.append({"arquivo": relativo, "peca": peca, "genero": genero, "linha_dataset": linha["indice"],
                             "descricao": linha["descricao"], "corresponde_a_descricao": linha["corresponde"][peca]})

    print(f"2/3 Baixando {len(tarefas)} fotos ({args.por_peca} por peça e gênero)...")
    indice = defaultdict(lambda: defaultdict(list))
    with ThreadPoolExecutor(args.threads) as pool:
        for i, (peca, genero, relativo) in enumerate(pool.map(_baixar, tarefas), 1):
            if relativo:
                indice[peca][genero].append(relativo)
            if i % 100 == 0 or i == len(tarefas):
                print(f"    {i}/{len(tarefas)}")

    print("3/3 Gravando índice...")
    with open(os.path.join(temporaria, NOME_INDICE), "w", encoding="utf-8") as f:
        json.dump(indice, f, ensure_ascii=False, indent=1, sort_keys=True)
    with open(os.path.join(temporaria, "creditos.json"), "w", encoding="utf-8") as f:
        json.dump({"fonte": f"https://huggingface.co/datasets/{DATASET}", "fotos": creditos}, f, ensure_ascii=False, indent=1)
    shutil.rmtree(saida, ignore_errors=True)
    os.replace(temporaria, saida)

    tamanho = sum(os.path.getsize(os.path.join(d, a)) for d, _, arqs in os.walk(saida) for a in arqs)
    print(f"\nPronto em {time.time() - inicio:.0f}s: {sum(len(g) for p in indice.values() for g in p.values())} fotos, "
          f"{tamanho / 1e6:.1f} MB em {saida}")
    print("Peça                 corresponde à descrição (homem / mulher)")
    for peca in BUSCA_POR_PECA:
        partes = []
        for genero in GENEROS:
            sel = escolhas[(peca, genero)]
            partes.append(f"{sum(l['corresponde'][peca] for l in sel)}/{len(sel)}" if sel else "—")
        print(f"  {peca:20} {partes[0]:>5} / {partes[1]}")


if __name__ == "__main__":
    main()
