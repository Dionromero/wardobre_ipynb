"""Catálogo de regras: o "gabarito" usado para gerar os exemplos de treino da árvore.

Cada peça diz:
  - parte:  cima, baixo, casaco ou corpo_inteiro
  - genero: U (unissex), F (feminino) ou M (masculino)
  - clima:  Q (quente, >= 22°C), N (ameno, 15-22°C), F (frio, 10-15°C), MF (muito frio, < 10°C)
  - estilo: estilos em que a peça combina

Regra de ouro (verificada por cobertura_catalogo()): para TODO estilo, gênero e clima
existe pelo menos uma peça de cima, uma de baixo e, no frio, um casaco.

Gênero: TODAS as peças são "U" (unissex). O catálogo não restringe roupa por gênero;
se um grupo prefere certas peças, o modelo aprende isso pelos votos dos usuários
(app/services/feedback.py), e não por uma regra fixa escrita pela equipe.
O campo continua existindo ("F"/"M") caso alguma peça precise de restrição no futuro.
"""

Q, N, F, MF = "Q", "N", "F", "MF"
TODOS_CLIMAS = [Q, N, F, MF]


def _peca(parte, genero, clima, estilo):
    return {"parte": parte, "genero": genero, "clima": clima, "estilo": estilo}


CATALOGO_REGRAS = {
    # ---------------- CIMA ----------------
    "Camiseta Básica":    _peca("cima", ["U"], [Q, N], ["Casual", "Minimalista", "Verao", "Inverno", "Boho", "Workwear"]),
    "Camiseta Oversized": _peca("cima", ["U"], [Q, N, F, MF], ["Streetwear", "Grunge", "Y2K"]),
    "Camiseta Dry":       _peca("cima", ["U"], [Q, N, F, MF], ["Esportivo"]),
    "Regata Sport":       _peca("cima", ["U"], [Q], ["Esportivo", "Verao"]),
    "Camisa Social":      _peca("cima", ["U"], [Q, N, F, MF], ["Formal", "Glam"]),
    "Suéter":             _peca("cima", ["U"], [F, MF], ["Casual", "Inverno", "Minimalista", "Preppy", "Vintage", "Verao", "Boho"]),
    "Top Cropped":        _peca("cima", ["U"], [Q, N], ["Y2K", "Streetwear"]),
    "Blusa de Seda":      _peca("cima", ["U"], [Q, N], ["Glam", "Formal", "Minimalista"]),
    "Camisa Polo":        _peca("cima", ["U"], [Q, N], ["Preppy", "Casual", "Vintage"]),
    "Camisa Jeans":       _peca("cima", ["U"], [N, F], ["Workwear", "Vintage", "Casual", "Boho", "Verao"]),
    "Bata Estampada":     _peca("cima", ["U"], [Q, N], ["Boho", "Verao"]),
    "Camisa Xadrez":      _peca("cima", ["U"], [N, F, MF], ["Grunge", "Workwear", "Vintage", "Inverno"]),
    "Top de Brilho":      _peca("cima", ["U"], [Q, N], ["Glam", "Y2K"]),

    # ---------------- BAIXO ----------------
    "Jeans Reto":      _peca("baixo", ["U"], [N, F, MF], ["Casual", "Minimalista", "Inverno", "Verao", "Vintage", "Boho", "Preppy"]),
    "Jeans Rasgado":   _peca("baixo", ["U"], [Q, N, F], ["Grunge", "Streetwear", "Y2K", "Casual"]),
    "Calça Cargo":     _peca("baixo", ["U"], [N, F, MF], ["Streetwear", "Workwear", "Y2K"]),
    "Calça Social":    _peca("baixo", ["U"], [N, F, MF], ["Formal"]),
    "Legging":         _peca("baixo", ["U"], [Q, N, F, MF], ["Esportivo"]),
    "Short Esportivo": _peca("baixo", ["U"], [Q], ["Esportivo"]),
    "Saia Mídi":       _peca("baixo", ["U"], [Q, N], ["Formal", "Vintage", "Minimalista"]),
    "Saia Plissada":   _peca("baixo", ["U"], [Q, N], ["Preppy", "Y2K"]),
    "Calça Jogger":    _peca("baixo", ["U"], [N, F, MF], ["Esportivo", "Streetwear", "Casual"]),
    "Short Jeans":     _peca("baixo", ["U"], [Q], ["Casual", "Verao", "Grunge"]),
    "Calça de Couro":  _peca("baixo", ["U"], [F, MF], ["Grunge", "Glam"]),
    "Calça Wide Leg":  _peca("baixo", ["U"], [Q, N, F], ["Minimalista", "Glam", "Boho", "Verao"]),
    "Saia Longa":      _peca("baixo", ["U"], [Q, N], ["Boho", "Verao"]),
    "Minissaia":       _peca("baixo", ["U"], [Q, N], ["Y2K", "Glam", "Grunge"]),
    "Bermuda":         _peca("baixo", ["U"], [Q], ["Verao", "Casual", "Workwear", "Preppy", "Streetwear", "Boho"]),
    "Calça Chino":     _peca("baixo", ["U"], [Q, N, F], ["Preppy", "Formal", "Minimalista", "Workwear", "Vintage", "Inverno"]),
    "Calça Grossa":    _peca("baixo", ["U"], [MF], ["Inverno", "Workwear", "Casual"]),

    # ---------------- CASACO (no calor "Q" a resposta esperada é "Nada") ----------------
    "Moletom Hoodie":     _peca("casaco", ["U"], [N, F, MF], ["Casual", "Streetwear", "Grunge", "Verao"]),
    "Jaqueta Jeans":      _peca("casaco", ["U"], [N, F], ["Casual", "Vintage", "Boho", "Y2K", "Grunge"]),
    "Blazer":             _peca("casaco", ["U"], [N, F], ["Formal", "Preppy", "Minimalista", "Glam"]),
    "Jaqueta Sport":      _peca("casaco", ["U"], [N, F, MF], ["Esportivo"]),
    "Sobretudo":          _peca("casaco", ["U"], [MF], ["Formal", "Minimalista", "Inverno", "Preppy"]),
    "Cardigan":           _peca("casaco", ["U"], [N, F], ["Vintage", "Boho", "Preppy", "Minimalista", "Inverno"]),
    "Jaqueta Bomber":     _peca("casaco", ["U"], [N, F], ["Streetwear", "Y2K", "Casual"]),
    "Jaqueta de Couro":   _peca("casaco", ["U"], [F, MF], ["Grunge", "Glam", "Y2K"]),
    "Jaqueta Curta":      _peca("casaco", ["U"], [N], ["Verao", "Y2K", "Glam"]),
    "Jaqueta Utilitária": _peca("casaco", ["U"], [N, F, MF], ["Workwear"]),
    "Jaqueta de Pelo":    _peca("casaco", ["U"], [MF], ["Inverno", "Glam", "Boho", "Casual"]),
    "Trench Coat":        _peca("casaco", ["U"], [F, MF], ["Vintage", "Minimalista", "Inverno"]),

    # ---------------- CORPO INTEIRO (fora do modelo: não há saída para eles) ----------------
    "Vestido Casual": _peca("corpo_inteiro", ["U"], [Q, N], ["Casual"]),
    "Terno":          _peca("corpo_inteiro", ["U"], [N, F], ["Formal"]),
    "Vestido Social": _peca("corpo_inteiro", ["U"], [Q, N], ["Formal"]),
}


def definir_tipo_clima(temp):
    if temp >= 22: return Q
    if 15 <= temp < 22: return N
    if 10 <= temp < 15: return F
    return MF


def generos_permitidos(genero_usuario):
    if genero_usuario == "male": return ["M", "U"]
    if genero_usuario == "female": return ["F", "U"]
    return ["M", "F", "U"]


def filtrar(todas_classes, temperatura, genero_usuario, estilo_usuario):
    """Retorna as peças válidas para o cenário, separadas por parte, e o tipo de clima."""
    clima_atual = definir_tipo_clima(temperatura)
    permitidos = generos_permitidos(genero_usuario)

    recomendacao = {"cima": [], "baixo": [], "casaco": [], "corpo_inteiro": []}

    for nome, regras in CATALOGO_REGRAS.items():
        if estilo_usuario not in regras["estilo"]: continue
        if not any(g in permitidos for g in regras["genero"]): continue

        clima_ok = clima_atual in regras["clima"]
        if clima_atual == F and MF in regras["clima"]: clima_ok = True
        if clima_atual == N and Q in regras["clima"] and regras["parte"] == "cima": clima_ok = True

        if clima_ok:
            recomendacao[regras["parte"]].append(nome)

    return recomendacao, clima_atual


# Temperatura representativa de cada faixa, usada na verificação de cobertura.
_TEMP_EXEMPLO = {Q: 30, N: 18, F: 12, MF: 0}


def cobertura_catalogo(estilos, generos):
    """Lista os buracos do catálogo: (estilo, gênero, clima, parte) sem nenhuma peça válida."""
    buracos = []
    for est in estilos:
        for gen in generos:
            for clima, temp in _TEMP_EXEMPLO.items():
                gab, _ = filtrar(None, temp, gen, est)
                partes = ["cima", "baixo"] + (["casaco"] if clima in (F, MF) else [])
                buracos += [(est, gen, clima, p) for p in partes if not gab[p]]
    return buracos
