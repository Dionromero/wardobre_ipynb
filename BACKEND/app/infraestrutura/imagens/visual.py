"""Se a FOTO de uma peça combina com o estilo do look, lendo a descrição do dataset (em inglês).

O catálogo diz que a Saia Mídi serve para Formal, Vintage e Minimalista, mas cada foto do dataset
é uma saia mídi diferente: uma lisa de crepe cabe no Formal, uma floral com babados só no Vintage.
A descrição começa pelo padrão gráfico ("solid", "all over pattern", "lace", "sequin"...) e cita
detalhes ("floral", "ruffles", "ripped", "tailored"), que viram traços visuais. Cada estilo
prefere alguns traços e evita outros: a foto combina com o estilo se não tem nenhum traço evitado,
e quanto mais traços preferidos, mais a cara do estilo.

Usado por scripts/baixar_fotos.py (escolhe e marca as fotos do cache) e pelo provedor do Hugging Face.
"""
import re
from dataclasses import dataclass

TRACOS: dict[str, re.Pattern] = {nome: re.compile(padrao) for nome, padrao in {
    # Estampa corrida (floral à parte, porque alguns estilos aceitam uma e não a outra).
    "estampa": r"\b(all over pattern|other pattern|mixed solid/pattern|patterned|printed|all-over print|dots?|dotted|"
               r"paisley|leopard|zebra|animal print|camouflage|tie-dye)\b",
    "floral": r"\b(floral|flowers?|flowery)\b",
    # Estampa localizada, aplicações, frases: cara de streetwear.
    "grafico": r"\b(placement print|front print|print motif|printed motif|motifs?|slogan|text|logo|graphic|"
               r"application/3d|appliqu\w*|studded)\b|(?<!press-)\bstuds?\b",  # press-stud = botão de pressão
    "babado": r"\b(flounces?|flounced|frills?|frilled|ruffles?|ruffled|tiers|tiered)\b",
    "paete": r"\b(sequins?|sequinned|glitter\w*|metallic|lurex|rhinestones?|beads?|beaded|embellish\w*|sparkl\w*)\b",
    "acetinado": r"\b(satin|silk|velvet|velour)\b",
    "renda": r"(\blace\b(?!-up)|\b(crochet\w*|broderie|eyelet|embroider\w*|openwork)\b)",
    "desgaste": r"\b(ripped|distressed|trashed|frayed|raw.edge\w*|worn.look|heavily washed|destroyed)\b",
    "esporte": r"\b(sports?|functional|fast-drying|running|training|breathable|base layer|yoga|gym)\b",
    "listra_xadrez": r"\b(stripe|stripes|striped|pinstripe\w*|check|checked|checks|plaid|tartan|gingham|houndstooth)\b",
    "alfaiataria": r"\b(tailored|crepe|pencil|easy-iron|suit|creases|tuxedo|double-breasted)\b",
    "robusto": r"\b(twill|canvas|sturdy|utility|cargo|durable|workwear|ripstop|cordura)\b",
    "couro": r"\b(leather|biker|patent)\b",
    "quente": r"\b(wool|padded|fleece|pile|faux fur|teddy|quilted|thermal|thick|chunky|wadded|insulat\w*|warm)\b",
    "leve": r"\b(linen|airy|chiffon|mesh|voile|gauze|lightweight|crinkled|thin)\b",
}.items()}

# Padrão gráfico "liso" no início da descrição (o dataset sempre começa por ele).
_LISO = re.compile(r"^(solid|melange|denim|chambray|slub|treatment)\b")
_NAO_LISO = ("estampa", "floral", "grafico", "babado", "paete", "listra_xadrez", "renda")


@dataclass(frozen=True)
class VisualDoEstilo:
    preferir: frozenset[str]
    evitar: frozenset[str]


def _v(preferir: str, evitar: str) -> VisualDoEstilo:
    return VisualDoEstilo(frozenset(preferir.split()), frozenset(evitar.split()))


VISUAL_DO_ESTILO: dict[str, VisualDoEstilo] = {
    "Formal":      _v("liso alfaiataria", "estampa floral grafico babado paete desgaste esporte"),
    "Minimalista": _v("liso", "estampa floral grafico babado paete desgaste renda listra_xadrez"),
    "Preppy":      _v("listra_xadrez alfaiataria", "grafico paete desgaste esporte"),
    "Glam":        _v("paete acetinado renda", "grafico desgaste esporte robusto"),
    "Boho":        _v("floral estampa renda babado leve", "grafico paete desgaste esporte alfaiataria"),
    "Vintage":     _v("floral listra_xadrez renda estampa", "grafico paete desgaste esporte"),
    "Grunge":      _v("desgaste listra_xadrez couro", "floral babado paete esporte alfaiataria"),
    "Streetwear":  _v("grafico", "floral babado renda acetinado alfaiataria paete"),
    "Y2K":         _v("paete grafico estampa", "alfaiataria esporte"),
    "Esportivo":   _v("esporte", "floral babado renda paete acetinado alfaiataria desgaste"),
    "Casual":      _v("liso", "babado paete acetinado"),
    "Workwear":    _v("robusto", "floral babado renda paete acetinado alfaiataria"),
    "Verao":       _v("leve", "quente paete"),
    "Inverno":     _v("quente", "leve paete"),
}


def tracos(descricao: str) -> frozenset[str]:
    texto = descricao.lower()
    achados = {nome for nome, padrao in TRACOS.items() if padrao.search(texto)}
    if _LISO.match(texto) and not achados.intersection(_NAO_LISO):
        achados.add("liso")
    return frozenset(achados)


def combina(descricao: str, estilo: str) -> bool:
    """A foto não tem nenhum traço que o estilo evita (estilo desconhecido: combina)."""
    visual = VISUAL_DO_ESTILO.get(estilo)
    return visual is None or not (tracos(descricao) & visual.evitar)


def afinidade(descricao: str, estilo: str) -> int:
    """Quantos traços preferidos pelo estilo a foto tem (mais = mais a cara do estilo)."""
    visual = VISUAL_DO_ESTILO.get(estilo)
    return len(tracos(descricao) & visual.preferir) if visual else 0


def tem_a_cara(descricao: str, estilo: str) -> bool:
    return combina(descricao, estilo) and afinidade(descricao, estilo) > 0


def estilos_da_foto(descricao: str, estilos, grupo) -> list[str]:
    """Para quais `estilos` mostrar a foto, comparando com as outras fotos da mesma peça (`grupo`).

    Se alguma foto do grupo tem a cara do estilo, só essas servem: no Vintage, a saia mídi
    estampada, não a lisa (que não destoa, mas também não tem cara de vintage). Se nenhuma
    tem, basta não destoar.
    """
    grupo = list(grupo)
    return [e for e in estilos
            if tem_a_cara(descricao, e) or (combina(descricao, e) and not any(tem_a_cara(d, e) for d in grupo))]
