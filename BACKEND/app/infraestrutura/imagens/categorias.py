"""Como encontrar a foto de cada peça no dataset deadprogram/clothes-with-class (Hugging Face).

Cada peça do catálogo aponta para:
  - categoria: valor da coluna "clothing" do dataset (ver CATEGORIAS_DO_DATASET)
  - palavras:  termos da descrição (em inglês) que indicam a peça certa, do mais forte para o mais fraco;
               ex.: "pleated" -> Saia Plissada. A foto cuja descrição tem o termo mais forte é preferida.
  - excluir:   termos que indicam outra peça com o mesmo rótulo (o dataset tem rótulos imprecisos:
               há vestidos marcados como "blouses" e calças esportivas como "shorts")
  - exigir:    se houver, a descrição precisa ter pelo menos um destes termos (ex.: "jeans")

Usado pelo script scripts/baixar_fotos.py (que monta o cache local) e pelo provedor do Hugging Face.
"""
import re
from dataclasses import dataclass

# Valores da coluna "clothing" (levantados via datasets-server.huggingface.co/statistics).
CATEGORIAS_DO_DATASET = frozenset({
    "blouses", "cardigans", "coats", "denim", "dresses", "graphic", "hoodies", "jackets", "jumpsuits",
    "leggings", "pants", "polos", "rompers", "shirts", "shorts", "skirts", "suiting", "sweaters",
    "sweatshirts", "tanks", "tees", "vests",
})

# Gênero do usuário -> valor da coluna "gender" do dataset (None = qualquer um).
GENERO_NO_DATASET = {"male": "men", "female": "women", "unisex": None}

_NAO_E_PARTE_DE_CIMA = ("dress", "jumpsuit", "playsuit", "trousers", "skirt", "shorts")
# "panel at the top" = linha de gestante (cós alto elástico): não representa a peça comum.
_NAO_E_PARTE_DE_BAIXO = ("dress", "jacket", "shirt", "jumpsuit", "playsuit", "blouse", "panel at the top", "maternity")
_NAO_E_CASACO = ("dress", "trousers", "skirt", "shorts")
_JEANS_NAO = _NAO_E_PARTE_DE_BAIXO + ("shorts", "skirt", "dungarees", "bib")


@dataclass(frozen=True)
class BuscaFoto:
    categoria: str
    palavras: tuple[str, ...] = ()
    excluir: tuple[str, ...] = ()
    exigir: tuple[str, ...] = ()

    def descricao_corresponde(self, descricao: str) -> bool:
        return self.forca(descricao) is not None

    def descricao_excluida(self, descricao: str) -> bool:
        return _contem(descricao, self.excluir) or (bool(self.exigir) and not _contem(descricao, self.exigir))

    def forca(self, descricao: str) -> int | None:
        """Posição do termo mais forte presente (0 = melhor); None se nenhum termo aparece."""
        return next((i for i, termo in enumerate(self.palavras) if _contem(descricao, (termo,))), None)


def _contem(texto: str, termos: tuple[str, ...]) -> bool:
    # \b no início: "sequin" casa com "sequinned", mas "top" não casa com "stop".
    return any(re.search(r"\b" + re.escape(t), texto.lower()) for t in termos)


def _cima(categoria, *palavras):
    return BuscaFoto(categoria, palavras, _NAO_E_PARTE_DE_CIMA)


def _baixo(categoria, *palavras):
    return BuscaFoto(categoria, palavras, _NAO_E_PARTE_DE_BAIXO)


def _casaco(categoria, *palavras):
    return BuscaFoto(categoria, palavras, _NAO_E_CASACO)


BUSCA_POR_PECA: dict[str, BuscaFoto] = {
    # ---------------- CIMA ----------------
    "Camiseta Básica":    _cima("tees", "basic", "plain", "solid"),
    "Camiseta Oversized": _cima("tees", "oversized", "loose", "relaxed", "boxy", "wide"),
    "Camiseta Dry":       _cima("tees", "sports", "running", "training", "fast-drying", "functional"),
    "Regata Sport":       _cima("tanks", "sports", "running", "training", "fast-drying"),
    "Camisa Social":      _cima("shirts", "easy-iron", "slim fit", "poplin", "cutaway", "formal"),
    "Suéter":             BuscaFoto("sweaters", ("jumper", "sweater", "knit"), _NAO_E_PARTE_DE_CIMA + ("cardigan",)),
    "Top Cropped":        _cima("tanks", "cropped", "crop"),
    "Blusa de Seda":      _cima("blouses", "satin", "silk", "chiffon"),
    "Camisa Polo":        _cima("polos", "polo"),
    "Camisa Jeans":       _cima("shirts", "denim", "chambray"),
    "Bata Estampada":     _cima("blouses", "patterned", "printed", "floral", "print"),
    "Camisa Xadrez":      _cima("shirts", "checked", "plaid", "flannel", "tartan"),
    "Top de Brilho":      _cima("blouses", "sequin", "metallic", "shimmer", "lurex", "sparkl", "glitter"),
    "Camisa de Linho":    BuscaFoto("shirts", ("linen",), _NAO_E_PARTE_DE_CIMA, ("linen",)),

    # ---------------- BAIXO ----------------
    "Jeans Reto":      BuscaFoto("denim", ("straight",), _JEANS_NAO + ("ripped", "distressed", "trashed", "worn"), ("jeans",)),
    "Jeans Rasgado":   BuscaFoto("denim", ("ripped", "distressed", "trashed", "hard-worn", "worn"), _JEANS_NAO, ("jeans",)),
    "Calça Cargo":     _baixo("pants", "cargo", "utility"),
    "Calça Social":    _baixo("suiting", "suit trousers", "tailored", "pressed creases", "creases"),
    "Legging":         _baixo("leggings", "leggings", "tights"),
    "Short Esportivo": BuscaFoto("shorts", ("sports", "running", "training", "mesh"), _NAO_E_PARTE_DE_BAIXO + ("trousers",)),
    "Saia Mídi":       _baixo("skirts", "midi", "calf-length"),
    "Saia Plissada":   BuscaFoto("skirts", ("pleated", "pleats"), _NAO_E_PARTE_DE_BAIXO + ("shorts",)),
    "Calça Jogger":    BuscaFoto("pants", ("joggers", "jogger"), _NAO_E_PARTE_DE_BAIXO + ("cargo", "wide elastication at the waist"), ("jogger",)),
    "Short Jeans":     BuscaFoto("shorts", ("denim",), _NAO_E_PARTE_DE_BAIXO + ("trousers",)),
    "Calça de Couro":  _baixo("pants", "leather", "imitation leather", "faux leather", "coated"),
    "Calça Wide Leg":  _baixo("pants", "wide-leg", "wide leg", "wide legs", "wide-cut", "palazzo", "flared", "culottes"),
    "Saia Longa":      _baixo("skirts", "maxi", "long", "ankle-length"),
    "Minissaia":       _baixo("skirts", "mini", "short skirt"),
    "Bermuda":         BuscaFoto("shorts", ("knee-length", "chino shorts", "bermuda", "cargo shorts"), _NAO_E_PARTE_DE_BAIXO + ("trousers",)),
    "Calça Chino":     _baixo("pants", "chino"),
    "Calça Grossa":    _baixo("pants", "thick", "wool", "corduroy", "lined", "padded", "fleece"),
    "Calça de Linho":  BuscaFoto("pants", ("linen",), _NAO_E_PARTE_DE_BAIXO, ("linen",)),

    # ---------------- CASACO ----------------
    "Moletom Hoodie":     _casaco("hoodies", "hood"),
    "Jaqueta Jeans":      _casaco("jackets", "denim"),
    "Blazer":             BuscaFoto("suiting", ("blazer", "jacket"), _NAO_E_CASACO + ("waistcoat",)),
    "Jaqueta Sport":      _casaco("jackets", "sports", "running", "windproof", "training", "track"),
    "Sobretudo":          _casaco("coats", "wool", "coat"),
    "Cardigan":           _casaco("cardigans", "cardigan"),
    "Jaqueta Bomber":     _casaco("jackets", "bomber"),
    # Precisa dizer "leather": há jaqueta "biker" de tecido e de beisebol com só as mangas de couro.
    "Jaqueta de Couro":   BuscaFoto("jackets", ("leather", "biker", "imitation leather", "faux leather"),
                                    _NAO_E_CASACO + ("baseball", "leather sleeves"), ("leather",)),
    "Jaqueta Curta":      _casaco("jackets", "cropped", "short"),
    "Jaqueta Utilitária": _casaco("jackets", "utility", "cargo", "field", "safari", "workwear"),
    # A peça inteira de pelo; "faux fur" sozinho casaria com casacos que só têm gola ou capuz de pele.
    "Jaqueta de Pelo":    _casaco("coats", "faux fur coat", "faux fur jacket", "in soft faux fur", "in long faux fur",
                                  "in soft pile", "teddy", "shearling"),
    "Trench Coat":        _casaco("coats", "trench"),
    "Jaqueta Puffer":     BuscaFoto("jackets", ("puffer", "padded", "quilted"), _NAO_E_CASACO + ("gilet", "vest")),
}
