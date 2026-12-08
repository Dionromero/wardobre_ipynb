"""Fotos das peças: dataset do Hugging Face, com fallback para placeholders.

Implementa a porta ProvedorImagens do domínio.
"""
import base64
import io
import random

from app.infraestrutura.imagens.categorias import BUSCA_POR_PECA, GENERO_NO_DATASET
from app.infraestrutura.imagens.visual import combina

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

    def buscar(self, nome_peca, genero, estilo=None):
        if not nome_peca or nome_peca == "Nada":
            return None

        dataset = self._obter_dataset()
        busca = BUSCA_POR_PECA.get(nome_peca)
        if dataset and busca:
            try:
                foto = self._procurar(dataset, busca, GENERO_NO_DATASET.get(genero), estilo)
                if foto is not None:
                    return imagem_para_base64(foto)
            except Exception:
                pass

        return obter_imagem_fallback(nome_peca)

    @staticmethod
    def _procurar(dataset, busca, genero_alvo, estilo=None):
        """Foto cuja descrição corresponde à peça (mesmas regras de scripts/baixar_fotos.py).

        Só a categoria não basta: "shirts" traz camisa social quando a peça é a Camisa Jeans.
        Também não usa foto da seção de outro gênero (ex.: calça feminina no look masculino),
        nem foto que destoa do estilo (ex.: saia estampada com babados num look Formal).
        """
        melhor, melhor_forca = None, None
        for item in dataset.skip(random.randint(0, 300)).take(60):
            if item["clothing"] != busca.categoria or (genero_alvo and item["gender"] != genero_alvo):
                continue
            descricao = item.get("description") or ""
            forca = busca.forca(descricao)
            if forca is None or busca.descricao_excluida(descricao) or (estilo and not combina(descricao, estilo)):
                continue
            if forca == 0:
                return item["image"]
            if melhor_forca is None or forca < melhor_forca:
                melhor, melhor_forca = item["image"], forca
        return melhor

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
