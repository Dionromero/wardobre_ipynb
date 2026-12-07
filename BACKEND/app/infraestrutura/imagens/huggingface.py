"""Fotos das peças: dataset do Hugging Face, com fallback para placeholders.

Implementa a porta ProvedorImagens do domínio.
"""
import base64
import io
import random

from app.infraestrutura.imagens.categorias import GENERO_NO_DATASET, categoria_da_peca

DATASET_NOME = "deadprogram/clothes-with-class"

# Backup de Imagens (Se dataset falhar)
IMAGENS_RESERVA = {
    "pes": "https://images.unsplash.com/photo-1549298916-b41d501d3772?w=600&q=80",
    "cima": "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?w=600&q=80",
    "baixo": "https://images.unsplash.com/photo-1541099649105-f69ad21f3246?w=600&q=80",
    "casaco": "https://images.unsplash.com/photo-1551028919-ac7edd05b6ea?w=600&q=80",
}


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


class ImagensHuggingFace:
    def __init__(self, usar_dataset: bool = True):
        self.usar_dataset = usar_dataset
        self._dataset = None
        self._tentado = False

    def imagem_calcado(self) -> str:
        return IMAGENS_RESERVA["pes"]  # sapato fixo

    def buscar(self, nome_peca, genero):
        if not nome_peca or nome_peca == "Nada":
            return None

        dataset = self._obter_dataset()
        categoria = categoria_da_peca(nome_peca)
        if dataset and categoria:
            try:
                # Busca rápida no stream
                iterator = dataset.skip(random.randint(0, 300)).take(60)
                genero_alvo = GENERO_NO_DATASET.get(genero)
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

    def _obter_dataset(self):
        """Abre o stream do dataset uma única vez (na primeira busca), sem travar o boot do servidor."""
        if self._tentado or not self.usar_dataset:
            return self._dataset
        self._tentado = True
        try:
            from datasets import load_dataset
            self._dataset = load_dataset(DATASET_NOME, split="train", streaming=True)
        except Exception:
            self._dataset = None
        return self._dataset
