"""Busca fotos das peças no dataset do Hugging Face, com fallback para placeholders."""
import base64
import io
import random

from app import config

DATASET_NOME = "deadprogram/clothes-with-class"
_dataset_stream = None
_dataset_tentado = False

# Mapeamento para Imagens (IA -> Dataset)
NOME_PARA_CATEGORIA = {
    "Camiseta Básica": "tees", "Camiseta Oversized": "tees", "Camiseta Dry": "tees", "Regata Sport": "tanks",
    "Camisa Social": "shirts", "Suéter": "sweaters", "Top Cropped": "tops",
    "Camisa Polo": "shirts", "Camisa Jeans": "shirts", "Blusa de Seda": "tops", "Bata Estampada": "tops",
    "Camisa Xadrez": "shirts", "Top de Brilho": "tops",

    "Jeans Reto": "jeans", "Jeans Rasgado": "jeans", "Calça Cargo": "pants", "Calça Social": "pants",
    "Legging": "leggings", "Short Esportivo": "shorts", "Short Jeans": "shorts",
    "Saia Mídi": "skirts", "Calça Jogger": "joggers", "Calça de Couro": "pants",
    "Calça Wide Leg": "pants", "Saia Longa": "skirts", "Minissaia": "skirts", "Bermuda": "shorts",
    "Calça Chino": "pants", "Calça Grossa": "pants",

    "Moletom Hoodie": "hoodies", "Jaqueta Jeans": "jackets", "Blazer": "blazers",
    "Jaqueta Sport": "jackets", "Cardigan": "cardigans", "Sobretudo": "coats", "Jaqueta Bomber": "jackets",
    "Jaqueta de Couro": "jackets", "Jaqueta Curta": "jackets", "Jaqueta Utilitária": "jackets",
    "Jaqueta de Pelo": "jackets", "Trench Coat": "coats", "Nada": None,
}

# Backup de Imagens (Se dataset falhar)
IMAGENS_RESERVA = {
    "pes": "https://images.unsplash.com/photo-1549298916-b41d501d3772?w=600&q=80",
    "cima": "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=600&q=80",
    "baixo": "https://images.unsplash.com/photo-1541099649105-f69ad21f3246?w=600&q=80",
    "casaco": "https://images.unsplash.com/photo-1551028919-ac7edd05b6ea?w=600&q=80",
}


def _obter_dataset():
    """Abre o stream do dataset uma única vez (na primeira busca), sem travar o boot do servidor."""
    global _dataset_stream, _dataset_tentado
    if _dataset_tentado or not config.USAR_DATASET_IMAGENS:
        return _dataset_stream
    _dataset_tentado = True
    try:
        from datasets import load_dataset
        _dataset_stream = load_dataset(DATASET_NOME, split="train", streaming=True)
    except Exception:
        _dataset_stream = None
    return _dataset_stream


def obter_imagem_fallback(texto):
    if not texto or texto == "-" or texto == "Nada":
        return "https://placehold.co/1x1/ffffff/ffffff"
    return f"https://placehold.co/600x800/1e293b/ffffff?font=montserrat&text={texto.upper()}"


def imagem_para_base64(pil_img):
    try:
        data = io.BytesIO()
        if pil_img.mode != "RGB":
            pil_img = pil_img.convert("RGB")
        pil_img.save(data, "JPEG")
        encoded = base64.b64encode(data.getvalue())
        return "data:image/jpeg;base64," + encoded.decode("utf-8")
    except Exception:
        return None


def buscar_imagem(nome_peca, genero):
    if not nome_peca or nome_peca == "Nada":
        return None

    dataset = _obter_dataset()
    categoria = NOME_PARA_CATEGORIA.get(nome_peca)
    if dataset and categoria:
        try:
            # Busca rápida no stream
            iterator = dataset.skip(random.randint(0, 300)).take(60)
            genero_alvo = None if genero == "unisex" else ("women" if genero == "female" else "men")
            # Prefere foto do mesmo gênero; se o dataset não tiver a peça nessa seção
            # (ex.: saia na seção masculina), usa a de qualquer gênero.
            qualquer_genero = None
            for item in iterator:
                if item["clothing"] != categoria:
                    continue
                if not genero_alvo or item["gender"] == genero_alvo:
                    return imagem_para_base64(item["image"])
                qualquer_genero = qualquer_genero or item["image"]
            if qualquer_genero is not None:
                return imagem_para_base64(qualquer_genero)
        except Exception:
            pass

    return obter_imagem_fallback(nome_peca)
