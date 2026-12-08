"""
Avaliação 80/20 do modelo Estilista — Árvores de Decisão (Wardrobe IA) — AV3 Projeto Integrador.

Executa e registra automaticamente as evidências exigidas pelo edital:
1) Divisão 80/20 aleatória (train_test_split) com acurácia, precisão, revocação, F1 e matrizes de confusão.
2) Divisão 80/20 sem data leakage (GroupShuffleSplit por combinação única de temperatura, gênero e estilo).
3) Reteste dos casos que eram limitações na versão anterior (estilos sem regra, clima extremo, Formal no calor).
4) Validação exaustiva: TODOS os cenários (cada grau de -20°C a 50°C x gêneros x estilos) conferidos contra o catálogo.
4) Exporta planilhas CSV (UTF-8 com BOM para abrir direto no Excel/Sheets), gráficos PNG e resumo TXT.

Uso:
    python scripts/avaliar_modelo.py   (a partir da pasta BACKEND)
    python scripts/avaliar_modelo.py --saida /outra/pasta   (não sobrescreve evidencias_testes/)
"""

import argparse
import os
import random
import sys
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import GroupShuffleSplit, train_test_split

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import EVIDENCIAS_DIR  # noqa: E402
from app.dominio.vestuario import ESTILOS, GENEROS, TEMP_MAX, TEMP_MIN, Cenario, peca_valida, pecas_validas  # noqa: E402
from app.infraestrutura.ml.arvores import (  # noqa: E402
    FEATURES,
    FEATURES_POR_PARTE,
    MAX_DEPTH,
    MIN_SAMPLES_LEAF,
    PARTES,
    ROUPAS_BAIXO,
    ROUPAS_CASACO,
    ROUPAS_CIMA,
    preparar_dados_entrada,
)
from app.infraestrutura.ml.arvores import ArvoresEstilista as Estilista  # noqa: E402
from app.infraestrutura.ml.treino import N_EXEMPLOS, gerar_exemplos, validar_todos_cenarios  # noqa: E402

# --- CONFIGURAÇÕES DO EXPERIMENTO ---
SEED = 42
TEST_SIZE = 0.20
PROFUNDIDADES_CURVA = list(range(1, 21))  # profundidades testadas na curva de complexidade

OUT_DIR = str(EVIDENCIAS_DIR)


def fixar_sementes(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)


def gerar_dataset(seed: int = SEED):
    """Mesmo gerador de app/infraestrutura/ml/treino.py (com seed fixa), acrescido dos índices das peças."""
    X, df = gerar_exemplos(N_EXEMPLOS, seed)
    df["y_cima_idx"] = [ROUPAS_CIMA.index(p) for p in df["real_cima"]]
    df["y_baixo_idx"] = [ROUPAS_BAIXO.index(p) for p in df["real_baixo"]]
    df["y_casaco_idx"] = [ROUPAS_CASACO.index(p) for p in df["real_casaco"]]
    return df, X


def rotulos(df: pd.DataFrame, idx: np.ndarray) -> dict:
    """Peça correta (nome) de cada parte do look para as linhas idx."""
    return {parte: df[f"real_{parte}"].values[idx] for parte in PARTES}


def treinar_modelo(X_train: np.ndarray, y_train: dict, max_depth: int = MAX_DEPTH, seed: int = SEED) -> Estilista:
    """Treina as 3 árvores usando APENAS o conjunto de treino."""
    fixar_sementes(seed)
    return Estilista(max_depth=max_depth, min_samples_leaf=MIN_SAMPLES_LEAF, seed=seed).fit(X_train, y_train)


def curva_profundidade(X_train, y_train, X_test, y_test) -> pd.DataFrame:
    """Acurácia média (3 partes) no treino e no teste para cada profundidade máxima da árvore.

    Substitui a "curva de loss" da rede neural: mostra onde a árvore para de melhorar
    e passa a decorar o treino (overfitting).
    """
    linhas = []
    for d in PROFUNDIDADES_CURVA:
        m = treinar_modelo(X_train, y_train, max_depth=d)
        p_tr, p_te = m.predict(X_train), m.predict(X_test)
        linhas.append({
            "profundidade": d,
            "acc_treino": float(np.mean([(p_tr[k] == y_train[k]).mean() for k in PARTES])),
            "acc_teste": float(np.mean([(p_te[k] == y_test[k]).mean() for k in PARTES])),
        })
    return pd.DataFrame(linhas)


def plotar_matriz_confusao(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    nomes_classes: list[str],
    titulo: str,
    caminho_png: str,
    ax=None,
):
    """Gera matriz de confusão nítida apenas com as classes presentes nos dados reais ou previstos."""
    indices_presentes = sorted(set(y_true.tolist()) | set(y_pred.tolist()))
    rotulos = [nomes_classes[i] for i in indices_presentes]
    cm = confusion_matrix(y_true, y_pred, labels=indices_presentes)

    criou_fig = ax is None
    if criou_fig:
        fig_size = max(5.2, len(rotulos) * 1.15)
        fig, ax = plt.subplots(figsize=(fig_size, fig_size * 0.84))

    im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
    if criou_fig:
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    ax.set(
        xticks=np.arange(len(rotulos)),
        yticks=np.arange(len(rotulos)),
        xticklabels=rotulos,
        yticklabels=rotulos,
        ylabel="Rótulo Real (Gabarito)",
        xlabel="Previsão da Árvore de Decisão",
        title=titulo,
    )
    plt.setp(ax.get_xticklabels(), rotation=28, ha="right", rotation_mode="anchor", fontsize=9)
    plt.setp(ax.get_yticklabels(), fontsize=9)

    limiar = cm.max() / 2.0 if cm.max() > 0 else 0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            total_linha = cm[i].sum()
            pct = (cm[i, j] / total_linha * 100.0) if total_linha > 0 else 0.0
            texto = f"{cm[i, j]}\n({pct:.0f}%)" if cm[i, j] > 0 else "0"
            ax.text(
                j,
                i,
                texto,
                ha="center",
                va="center",
                fontsize=8.5,
                fontweight="bold" if i == j else "normal",
                color="white" if cm[i, j] > limiar else "#0f172a",
            )

    if criou_fig:
        fig.tight_layout()
        fig.savefig(caminho_png, dpi=160, bbox_inches="tight", facecolor="white")
        plt.close(fig)


def plotar_curva_profundidade(curva: pd.DataFrame, caminho_png: str) -> None:
    fig, ax = plt.subplots(figsize=(7.6, 4.3))
    ax.plot(curva["profundidade"], curva["acc_treino"] * 100, label="Acurácia de Treino (80%)", color="#2563eb", linewidth=2.2, marker="o")
    ax.plot(curva["profundidade"], curva["acc_teste"] * 100, label="Acurácia de Teste (20%)", color="#f59e0b", linewidth=2.2, linestyle="--", marker="o")
    if MAX_DEPTH is not None:
        ax.axvline(MAX_DEPTH, color="#10b981", linestyle=":", linewidth=2, label=f"Profundidade escolhida ({MAX_DEPTH})")
    ax.set_title("Complexidade da Árvore — Acurácia vs. Profundidade Máxima", fontsize=11.5, fontweight="bold")
    ax.set_xlabel("Profundidade máxima (max_depth)")
    ax.set_ylabel("Acurácia exata média das 3 partes (%)")
    ax.set_xticks(curva["profundidade"])
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(frameon=True)
    fig.tight_layout()
    fig.savefig(caminho_png, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def plotar_importancia_features(modelo: Estilista, caminho_png: str, top: int = 8) -> None:
    """Quais entradas a árvore mais usou para decidir (feature_importances_)."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    for ax, (parte, arvore) in zip(axes, modelo.arvores.items()):
        imp = pd.Series(arvore.feature_importances_, index=FEATURES_POR_PARTE[parte]).sort_values(ascending=True).tail(top)
        ax.barh(imp.index, imp.values * 100, color="#2563eb")
        ax.set_title(f"Árvore {parte.capitalize()}", fontweight="bold")
        ax.set_xlabel("Importância (%)")
        ax.grid(axis="x", linestyle=":", alpha=0.6)
    fig.suptitle("Importância de cada entrada na decisão das árvores", fontsize=12.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(caminho_png, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def plotar_comparativo(df_resumo: pd.DataFrame, caminho_png: str) -> None:
    sub = df_resumo[df_resumo["experimento"] == "80_20_aleatorio"].copy()
    labels = sub["saida"].tolist()
    x = np.arange(len(labels))
    w = 0.20

    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    b1 = ax.bar(x - 1.5 * w, sub["acuracia_exata"] * 100, w, label="Acurácia Exata", color="#2563eb")
    b2 = ax.bar(x - 0.5 * w, sub["precisao_macro"] * 100, w, label="Precisão (Macro)", color="#0891b2")
    b3 = ax.bar(x + 0.5 * w, sub["revocacao_macro"] * 100, w, label="Revocação (Macro)", color="#7c3aed")
    b4 = ax.bar(x + 1.5 * w, sub["adequacao_catalogo"] * 100, w, label="Adequação ao Catálogo (peça válida)", color="#10b981")

    for barras in (b1, b2, b3, b4):
        for bar in barras:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, h + 1.2, f"{h:.1f}%", ha="center", va="bottom", fontsize=7.8, fontweight="bold")

    ax.set_ylim(0, 114)
    ax.set_xticks(x)
    ax.set_xticklabels([s.capitalize() for s in labels], fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Percentual (%)")
    ax.set_title("Desempenho no Conjunto de Teste (80/20 Aleatório)", fontsize=12, fontweight="bold", pad=24)
    ax.grid(axis="y", linestyle=":", alpha=0.6)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, 1.07), ncol=4, frameon=False, fontsize=8.2)
    fig.tight_layout()
    fig.savefig(caminho_png, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def avaliar_experimento(
    nome_exp: str,
    descricao_exp: str,
    df: pd.DataFrame,
    X: np.ndarray,
    idx_train: np.ndarray,
    idx_test: np.ndarray,
):
    X_train, X_test = X[idx_train], X[idx_test]
    y_train, y_test = rotulos(df, idx_train), rotulos(df, idx_test)

    modelo = treinar_modelo(X_train, y_train)
    curva = curva_profundidade(X_train, y_train, X_test, y_test)

    previsto = modelo.predict(X_test)
    confianca = modelo.confianca(X_test)
    # Converte nomes -> índices do catálogo (usado nas métricas e matrizes de confusão)
    pred_c = np.array([ROUPAS_CIMA.index(p) for p in previsto["cima"]])
    pred_b = np.array([ROUPAS_BAIXO.index(p) for p in previsto["baixo"]])
    pred_k = np.array([ROUPAS_CASACO.index(p) for p in previsto["casaco"]])
    conf_c, conf_b, conf_k = confianca["cima"], confianca["baixo"], confianca["casaco"]

    df_test = df.iloc[idx_test].copy().reset_index(drop=True)
    df_test.insert(0, "id_teste", np.arange(1, len(df_test) + 1))
    df_test["prev_cima"] = [ROUPAS_CIMA[i] for i in pred_c]
    df_test["prev_baixo"] = [ROUPAS_BAIXO[i] for i in pred_b]
    df_test["prev_casaco"] = [ROUPAS_CASACO[i] for i in pred_k]
    df_test["conf_cima_pct"] = np.round(conf_c * 100, 1)
    df_test["conf_baixo_pct"] = np.round(conf_b * 100, 1)
    df_test["conf_casaco_pct"] = np.round(conf_k * 100, 1)

    df_test["acerto_exato_cima"] = df_test["prev_cima"] == df_test["real_cima"]
    df_test["acerto_exato_baixo"] = df_test["prev_baixo"] == df_test["real_baixo"]
    df_test["acerto_exato_casaco"] = df_test["prev_casaco"] == df_test["real_casaco"]

    df_test["valido_cima"] = [
        p in v.split(" | ") for p, v in zip(df_test["prev_cima"], df_test["validos_cima"])
    ]
    df_test["valido_baixo"] = [
        p in v.split(" | ") for p, v in zip(df_test["prev_baixo"], df_test["validos_baixo"])
    ]
    df_test["valido_casaco"] = [
        p in v.split(" | ") for p, v in zip(df_test["prev_casaco"], df_test["validos_casaco"])
    ]
    df_test["look_completo_valido"] = (
        df_test["valido_cima"] & df_test["valido_baixo"] & df_test["valido_casaco"]
    )

    resumo_linhas = []
    por_classe_linhas = []
    textos_report = [f"\n{'='*72}\n{descricao_exp}\nTreino: {len(idx_train)} | Teste: {len(idx_test)}\n{'='*72}"]

    specs = [
        ("cima", df["y_cima_idx"].values[idx_test], pred_c, ROUPAS_CIMA, df_test["valido_cima"].mean()),
        ("baixo", df["y_baixo_idx"].values[idx_test], pred_b, ROUPAS_BAIXO, df_test["valido_baixo"].mean()),
        ("casaco", df["y_casaco_idx"].values[idx_test], pred_k, ROUPAS_CASACO, df_test["valido_casaco"].mean()),
    ]

    for nome_saida, y_true, y_pred, catalogo, taxa_valida in specs:
        acc = accuracy_score(y_true, y_pred)
        p_mac, r_mac, f1_mac, _ = precision_recall_fscore_support(
            y_true, y_pred, average="macro", zero_division=0
        )
        p_w, r_w, f1_w, _ = precision_recall_fscore_support(
            y_true, y_pred, average="weighted", zero_division=0
        )

        resumo_linhas.append({
            "experimento": nome_exp,
            "saida": nome_saida,
            "n_treino": len(idx_train),
            "n_teste": len(idx_test),
            "acuracia_exata": round(float(acc), 4),
            "precisao_macro": round(float(p_mac), 4),
            "revocacao_macro": round(float(r_mac), 4),
            "f1_macro": round(float(f1_mac), 4),
            "precisao_ponderada": round(float(p_w), 4),
            "revocacao_ponderada": round(float(r_w), 4),
            "f1_ponderado": round(float(f1_w), 4),
            "adequacao_catalogo": round(float(taxa_valida), 4),
            "look_completo_valido": round(float(df_test["look_completo_valido"].mean()), 4),
            "profundidade_arvore": int(modelo.arvores[nome_saida].get_depth()),
            "folhas_arvore": int(modelo.arvores[nome_saida].get_n_leaves()),
        })

        presentes = sorted(set(y_true.tolist()) | set(y_pred.tolist()))
        nomes_presentes = [catalogo[i] for i in presentes]
        rep_str = classification_report(
            y_true, y_pred, labels=presentes, target_names=nomes_presentes, zero_division=0, digits=4
        )
        rep_dict = classification_report(
            y_true, y_pred, labels=presentes, target_names=nomes_presentes, zero_division=0, output_dict=True
        )

        textos_report.append(
            f"\n--- Saída: {nome_saida.upper()} ---\n"
            f"Acurácia Exata: {acc*100:.2f}% | Adequação ao Catálogo (peça válida): {taxa_valida*100:.2f}%\n"
            f"{rep_str}"
        )

        for cls_name in nomes_presentes:
            m = rep_dict[cls_name]
            por_classe_linhas.append({
                "experimento": nome_exp,
                "saida": nome_saida,
                "classe": cls_name,
                "precisao": round(float(m["precision"]), 4),
                "revocacao": round(float(m["recall"]), 4),
                "f1_score": round(float(m["f1-score"]), 4),
                "suporte_amostras": int(m["support"]),
            })

    textos_report.append(
        f"Look completo válido (3 peças simultâneas permitidas): "
        f"{df_test['look_completo_valido'].mean()*100:.2f}%\n"
        + "Árvores — " + " | ".join(
            f"{p}: profundidade {a.get_depth()}, {a.get_n_leaves()} folhas" for p, a in modelo.arvores.items()
        ) + "\n"
    )

    colunas_csv = [
        "id_teste", "temperatura", "clima_regra", "genero", "estilo",
        "real_cima", "prev_cima", "conf_cima_pct", "acerto_exato_cima", "valido_cima", "validos_cima",
        "real_baixo", "prev_baixo", "conf_baixo_pct", "acerto_exato_baixo", "valido_baixo", "validos_baixo",
        "real_casaco", "prev_casaco", "conf_casaco_pct", "acerto_exato_casaco", "valido_casaco", "validos_casaco",
        "look_completo_valido",
    ]

    return (
        modelo,
        curva,
        df_test[colunas_csv],
        resumo_linhas,
        por_classe_linhas,
        "\n".join(textos_report),
        specs,
    )


def avaliar_casos_fora_do_treino(modelo: Estilista) -> pd.DataFrame:
    """Reteste dos cenários que eram limitações na versão anterior (Aula 09), conferindo se o look é válido."""
    casos = [
        (32, "male", "Formal", "Antes: lacuna (Formal sem calça para calor 'Q')"),
        (32, "female", "Formal", "Antes: lacuna (Formal feminino sem baixo para calor)"),
        (10, "male", "Inverno", "Antes: grupo esquecido (estilo no HTML sem regras)"),
        (28, "female", "Verao", "Antes: grupo esquecido (estilo no HTML sem regras)"),
        (18, "unisex", "Streetwear", "Antes: grupo esquecido (estilo sem regras)"),
        (20, "female", "Y2K", "Antes: grupo esquecido (estilo sem regras)"),
        (-15, "male", "Casual", "Antes: extrapolação (treino só ia até -5°C)"),
        (45, "female", "Casual", "Antes: extrapolação (treino só ia até 35°C)"),
        (5, "male", "Esportivo", "Antes: lacuna (Esportivo sem regra 'MF' < 10°C; sugeria Legging p/ male)"),
        (2, "male", "Formal", "Antes: lacuna (Formal sem regra 'MF' < 10°C)"),
    ]

    linhas = []
    for temp, gen, est, tipo_limite in casos:
        entrada = preparar_dados_entrada(temp, gen, est)
        prev, conf = modelo.predict(entrada), modelo.confianca(entrada)
        pc, pb, pk = prev["cima"][0], prev["baixo"][0], prev["casaco"][0]
        cc, cb, ck = (float(conf[p][0] * 100) for p in ("cima", "baixo", "casaco"))

        linhas.append({
            "temperatura": temp,
            "genero": gen,
            "estilo": est,
            "situacao_anterior": tipo_limite,
            "prev_cima": pc,
            "conf_cima_pct": round(cc, 1),
            "prev_baixo": pb,
            "conf_baixo_pct": round(cb, 1),
            "prev_casaco": pk,
            "conf_casaco_pct": round(ck, 1),
            "look_valido": _look_valido(temp, gen, est, pc, pb, pk),
        })
    return pd.DataFrame(linhas)


def _look_valido(temp, gen, est, cima, baixo, casaco) -> bool:
    validas = pecas_validas(Cenario(temp, gen, est))
    return all(peca_valida(validas, parte, peca) for parte, peca in (("cima", cima), ("baixo", baixo), ("casaco", casaco)))


def main() -> None:
    global OUT_DIR
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--saida", default=OUT_DIR, help="Pasta onde salvar as evidências (padrão: evidencias_testes/)")
    OUT_DIR = parser.parse_args().saida
    os.makedirs(OUT_DIR, exist_ok=True)
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print("Gerando dataset sintético (seed=42)...")
    df, X = gerar_dataset(SEED)
    total_validos = len(df)
    cenarios_unicos = df["cenario_id"].nunique()
    estilos_treinados = sorted(df["estilo"].unique().tolist())


    # --- EXPERIMENTO 1: 80/20 ALEATÓRIO (train_test_split) ---
    print("Executando Experimento 1: divisão 80/20 aleatória (train_test_split)...")
    todos_idx = np.arange(total_validos)
    idx_tr_aleat, idx_te_aleat = train_test_split(
        todos_idx, test_size=TEST_SIZE, random_state=SEED, shuffle=True
    )
    modelo_aleat, curva_aleat, df_te_aleat, res_aleat, cls_aleat, txt_aleat, specs_aleat = avaliar_experimento(
        "80_20_aleatorio",
        "EXPERIMENTO 1 — DIVISÃO 80/20 ALEATÓRIA (train_test_split)",
        df, X, idx_tr_aleat, idx_te_aleat,
    )

    # --- EXPERIMENTO 2: 80/20 SEM DATA LEAKAGE (GroupShuffleSplit) ---
    print("Executando Experimento 2: divisão 80/20 sem data leakage (cenários inéditos)...")
    gss = GroupShuffleSplit(n_splits=1, test_size=TEST_SIZE, random_state=SEED)
    idx_tr_grp, idx_te_grp = next(gss.split(todos_idx, groups=df["cenario_id"].values))
    _, _, df_te_grp, res_grp, cls_grp, txt_grp, specs_grp = avaliar_experimento(
        "80_20_sem_leakage",
        "EXPERIMENTO 2 — DIVISÃO 80/20 SEM DATA LEAKAGE (GroupShuffleSplit por cenário inédito)",
        df, X, idx_tr_grp, idx_te_grp,
    )

    # --- EXPERIMENTO 3: RETESTE DAS LIMITAÇÕES ANTERIORES ---
    print("Executando Experimento 3: reteste dos casos que eram limitações...")
    df_limites = avaliar_casos_fora_do_treino(modelo_aleat)

    # --- EXPERIMENTO 4: VALIDAÇÃO EM TODOS OS CENÁRIOS ---
    print("Executando Experimento 4: validação em todos os cenários possíveis...")
    taxa_todos, falhas_todos = validar_todos_cenarios(modelo_aleat)
    n_cenarios_total = (TEMP_MAX - TEMP_MIN + 1) * len(GENEROS) * len(ESTILOS)
    pd.DataFrame(falhas_todos, columns=["temperatura", "genero", "estilo", "parte", "previsto"]).to_csv(
        os.path.join(OUT_DIR, "falhas_todos_cenarios.csv"), index=False, encoding="utf-8-sig"
    )

    # --- SALVAR PLANILHAS CSV (utf-8-sig para Excel com acentos corretos) ---
    df_resumo = pd.DataFrame(res_aleat + res_grp)
    df_por_classe = pd.DataFrame(cls_aleat + cls_grp)

    df_te_aleat.to_csv(os.path.join(OUT_DIR, "casos_de_teste_80_20.csv"), index=False, encoding="utf-8-sig")
    df_te_grp.to_csv(os.path.join(OUT_DIR, "casos_de_teste_ineditos_sem_leakage.csv"), index=False, encoding="utf-8-sig")
    df_limites.to_csv(os.path.join(OUT_DIR, "casos_fora_do_treino_limitacoes.csv"), index=False, encoding="utf-8-sig")
    df_resumo.to_csv(os.path.join(OUT_DIR, "resumo_metricas.csv"), index=False, encoding="utf-8-sig")
    df_por_classe.to_csv(os.path.join(OUT_DIR, "relatorio_por_classe.csv"), index=False, encoding="utf-8-sig")

    # Histórico cumulativo de execuções (para registrar versões/experimentos)
    log_path = os.path.join(OUT_DIR, "registro_execucoes.csv")
    linha_log = pd.DataFrame([{
        "data_hora": agora,
        "seed": SEED,
        "n_tentativas": N_EXEMPLOS,
        "n_registros_validos": total_validos,
        "cenarios_unicos": cenarios_unicos,
        "modelo": "DecisionTreeClassifier",
        "max_depth": MAX_DEPTH,
        "min_samples_leaf": MIN_SAMPLES_LEAF,
        "acc_cima_80_20": res_aleat[0]["acuracia_exata"],
        "acc_baixo_80_20": res_aleat[1]["acuracia_exata"],
        "acc_casaco_80_20": res_aleat[2]["acuracia_exata"],
        "look_valido_80_20": res_aleat[0]["look_completo_valido"],
        "acc_cima_sem_leakage": res_grp[0]["acuracia_exata"],
        "acc_baixo_sem_leakage": res_grp[1]["acuracia_exata"],
        "acc_casaco_sem_leakage": res_grp[2]["acuracia_exata"],
        "look_valido_sem_leakage": res_grp[0]["look_completo_valido"],
        "look_valido_todos_cenarios": round(taxa_todos, 4),
    }])
    linha_log.to_csv(
        log_path,
        mode="a",
        header=not os.path.exists(log_path),
        index=False,
        encoding="utf-8-sig",
    )

    # --- SALVAR GRÁFICOS PNG ---
    print("Gerando gráficos PNG (matrizes de confusão, complexidade e comparativo)...")
    for nome_saida, y_true, y_pred, catalogo, _ in specs_aleat:
        plotar_matriz_confusao(
            y_true,
            y_pred,
            catalogo,
            f"Matriz de Confusão — {nome_saida.capitalize()} (Teste 80/20)",
            os.path.join(OUT_DIR, f"matriz_confusao_{nome_saida}.png"),
        )

    fig, axes = plt.subplots(1, 3, figsize=(30, 10))
    for ax, (nome_saida, y_true, y_pred, catalogo, _) in zip(axes, specs_grp):
        plotar_matriz_confusao(
            y_true,
            y_pred,
            catalogo,
            f"{nome_saida.capitalize()} (Cenários Inéditos)",
            "",
            ax=ax,
        )
    fig.suptitle("Matrizes de Confusão — Teste 80/20 Sem Data Leakage (Cenários Nunca Vistos)", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "matrizes_confusao_sem_leakage.png"), dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    plotar_curva_profundidade(curva_aleat, os.path.join(OUT_DIR, "curva_profundidade_arvore.png"))
    plotar_importancia_features(modelo_aleat, os.path.join(OUT_DIR, "importancia_features.png"))
    plotar_comparativo(df_resumo, os.path.join(OUT_DIR, "comparativo_metricas.png"))

    # --- SALVAR RELATÓRIO TEXTUAL COMPLETO ---
    cabecalho = (
        f"RELATÓRIO DE AVALIAÇÃO — WARDROBE IA (Árvores de Decisão / scikit-learn)\n"
        f"Data/Hora da execução: {agora}\n"
        f"Seed: {SEED} | max_depth: {MAX_DEPTH} | min_samples_leaf: {MIN_SAMPLES_LEAF} | Split: 80% treino / 20% teste\n"
        f"Exemplos gerados: {N_EXEMPLOS} | Registros válidos aproveitados: {total_validos} ({total_validos/N_EXEMPLOS*100:.1f}%)\n"
        f"Faixa de temperatura do treino: {TEMP_MIN}°C a {TEMP_MAX}°C (mesma faixa aceita pela API)\n"
        f"Combinações únicas (temp, gênero, estilo): {cenarios_unicos}\n"
        f"Estilos presentes no treino ({len(estilos_treinados)}/{len(ESTILOS)}): {', '.join(estilos_treinados)}\n"
        f"Entradas (features): {len(FEATURES)} — temperatura + {len(GENEROS)} gêneros + {len(ESTILOS)} estilos (one-hot);\n"
        f"árvores encadeadas: a de baixo recebe +3 (aquecimento, formalidade e jeans da peça de cima) e a do casaco +6\n"
        f"\nNOTA IMPORTANTE SOBRE ACURÁCIA EXATA vs. ADEQUAÇÃO AO CATÁLOGO:\n"
        f"Quando um cenário aceita vários looks, app/infraestrutura/ml/treino.py sorteia o look do gabarito com chance\n"
        f"proporcional à pontuação de estilismo (app/dominio/vestuario/estilismo.py): o melhor sai quase sempre, e looks\n"
        f"quase tão bons aparecem às vezes. A acurácia exata contra o rótulo sorteado penaliza esses looks igualmente\n"
        f"bons. Por isso reportamos também a adequação ao catálogo.\n"
        f"\nVALIDAÇÃO EM TODOS OS CENÁRIOS (Experimento 4): {taxa_todos*100:.2f}% dos {n_cenarios_total} looks possíveis "
        f"respeitam o catálogo de regras ({len(falhas_todos)} peças inválidas).\n"
    )
    bloco_limites = (
        f"\n{'='*72}\n"
        f"EXPERIMENTO 3 — RETESTE DOS CASOS QUE ERAM LIMITAÇÕES (Aula 09)\n"
        f"{'='*72}\n"
        f"{df_limites.to_string(index=False)}\n"
    )
    relatorio_final = cabecalho + txt_aleat + txt_grp + bloco_limites

    txt_path = os.path.join(OUT_DIR, "resumo_metricas.txt")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write(relatorio_final)

    print(relatorio_final)
    print(f"\nEvidências salvas com sucesso em: {OUT_DIR}")


if __name__ == "__main__":
    main()
