"""
Avaliação 80/20 do modelo NeuralStylist (Wardrobe IA) — AV3 Projeto Integrador.

Executa e registra automaticamente as evidências exigidas pelo edital:
1) Divisão 80/20 aleatória (train_test_split) com acurácia, precisão, revocação, F1 e matrizes de confusão.
2) Divisão 80/20 sem data leakage (GroupShuffleSplit por combinação única de temperatura, gênero e estilo).
3) Teste de casos fora do treino / limitações (estilos não treinados, clima extremo e Formal no calor).
4) Exporta planilhas CSV (UTF-8 com BOM para abrir direto no Excel/Sheets), gráficos PNG e resumo TXT.

Uso:
    python avaliar_modelo.py
"""

import os
import random
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from sklearn.model_selection import GroupShuffleSplit, train_test_split

from brain import (
    ESTILOS,
    GENEROS,
    ROUPAS_BAIXO,
    ROUPAS_CASACO,
    ROUPAS_CIMA,
    NeuralStylist,
    preparar_dados_entrada,
)
from motor_recomendacao import filtrar

# --- CONFIGURAÇÕES DO EXPERIMENTO ---
SEED = 42
N_TENTATIVAS = 20000
TEST_SIZE = 0.20
EPOCHS = 150
LEARNING_RATE = 0.005

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "evidencias_testes")


def fixar_sementes(seed: int = SEED) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def gerar_dataset(n_tentativas: int = N_TENTATIVAS, seed: int = SEED):
    """Gera o mesmo dataset sintético de train_brain.py, preservando metadados e opções válidas."""
    rng = random.Random(seed)
    registros = []
    tensores = []

    for _ in range(n_tentativas):
        temp = rng.randint(-5, 35)
        gen = rng.choice(GENEROS)
        est = rng.choice(ESTILOS)

        gabarito, clima = filtrar(None, temp, gen, est)

        if not gabarito["cima"] and not gabarito["corpo_inteiro"]:
            continue
        if not gabarito["baixo"] and not gabarito["corpo_inteiro"]:
            continue

        if gabarito["corpo_inteiro"] and rng.random() > 0.5:
            peca_c = rng.choice(gabarito["corpo_inteiro"])
            peca_b = "Jeans Reto"
        else:
            if not gabarito["cima"] or not gabarito["baixo"]:
                continue
            peca_c = rng.choice(gabarito["cima"])
            peca_b = rng.choice(gabarito["baixo"])

        peca_k = rng.choice(gabarito["casaco"]) if gabarito["casaco"] else "Nada"

        if peca_c in ROUPAS_CIMA and peca_b in ROUPAS_BAIXO and peca_k in ROUPAS_CASACO:
            validos_c = sorted(p for p in gabarito["cima"] if p in ROUPAS_CIMA)
            validos_b = sorted(p for p in gabarito["baixo"] if p in ROUPAS_BAIXO)
            validos_k = (
                sorted(p for p in gabarito["casaco"] if p in ROUPAS_CASACO)
                if gabarito["casaco"]
                else ["Nada"]
            )

            tensores.append(preparar_dados_entrada(temp, gen, est))
            registros.append({
                "temperatura": temp,
                "clima_regra": clima,
                "genero": gen,
                "estilo": est,
                "cenario_id": f"{temp}|{gen}|{est}",
                "y_cima_idx": ROUPAS_CIMA.index(peca_c),
                "y_baixo_idx": ROUPAS_BAIXO.index(peca_b),
                "y_casaco_idx": ROUPAS_CASACO.index(peca_k),
                "real_cima": peca_c,
                "real_baixo": peca_b,
                "real_casaco": peca_k,
                "validos_cima": " | ".join(validos_c),
                "validos_baixo": " | ".join(validos_b),
                "validos_casaco": " | ".join(validos_k),
            })

    df = pd.DataFrame(registros)
    X = torch.cat(tensores, dim=0)
    return df, X


def treinar_modelo(
    X_train: torch.Tensor,
    yc_train: torch.Tensor,
    yb_train: torch.Tensor,
    yk_train: torch.Tensor,
    X_test: torch.Tensor,
    yc_test: torch.Tensor,
    yb_test: torch.Tensor,
    yk_test: torch.Tensor,
    epochs: int = EPOCHS,
    lr: float = LEARNING_RATE,
    seed: int = SEED,
):
    """Treina NeuralStylist usando APENAS o conjunto de treino e acompanha a perda no teste."""
    fixar_sementes(seed)
    modelo = NeuralStylist()
    optimizer = optim.Adam(modelo.parameters(), lr=lr)
    loss_fn = nn.CrossEntropyLoss()

    historico = {"epoca": [], "loss_treino": [], "loss_teste": []}

    for epoch in range(1, epochs + 1):
        modelo.train()
        optimizer.zero_grad()
        out_c, out_b, out_k = modelo(X_train)
        loss_train = (
            loss_fn(out_c, yc_train)
            + loss_fn(out_b, yb_train)
            + loss_fn(out_k, yk_train)
        )
        loss_train.backward()
        optimizer.step()

        modelo.eval()
        with torch.no_grad():
            tc, tb, tk = modelo(X_test)
            loss_val = (
                loss_fn(tc, yc_test)
                + loss_fn(tb, yb_test)
                + loss_fn(tk, yk_test)
            )

        historico["epoca"].append(epoch)
        historico["loss_treino"].append(float(loss_train.item()))
        historico["loss_teste"].append(float(loss_val.item()))

    return modelo, pd.DataFrame(historico)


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
        xlabel="Previsão da Rede Neural",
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


def plotar_curva_loss(hist: pd.DataFrame, caminho_png: str) -> None:
    fig, ax = plt.subplots(figsize=(7.6, 4.3))
    ax.plot(hist["epoca"], hist["loss_treino"], label="Loss de Treino (80%)", color="#2563eb", linewidth=2.2)
    ax.plot(hist["epoca"], hist["loss_teste"], label="Loss de Teste (20%)", color="#f59e0b", linewidth=2.2, linestyle="--")
    ax.set_title("Evolução da Função de Perda (CrossEntropyLoss) — Treino vs. Teste", fontsize=11.5, fontweight="bold")
    ax.set_xlabel("Época")
    ax.set_ylabel("Perda Total (soma das 3 saídas)")
    ax.grid(True, linestyle=":", alpha=0.6)
    ax.legend(frameon=True)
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
    X: torch.Tensor,
    idx_train: np.ndarray,
    idx_test: np.ndarray,
):
    X_train, X_test = X[idx_train], X[idx_test]
    yc_train = torch.tensor(df["y_cima_idx"].values[idx_train], dtype=torch.long)
    yb_train = torch.tensor(df["y_baixo_idx"].values[idx_train], dtype=torch.long)
    yk_train = torch.tensor(df["y_casaco_idx"].values[idx_train], dtype=torch.long)

    yc_test = torch.tensor(df["y_cima_idx"].values[idx_test], dtype=torch.long)
    yb_test = torch.tensor(df["y_baixo_idx"].values[idx_test], dtype=torch.long)
    yk_test = torch.tensor(df["y_casaco_idx"].values[idx_test], dtype=torch.long)

    modelo, historico = treinar_modelo(
        X_train, yc_train, yb_train, yk_train,
        X_test, yc_test, yb_test, yk_test,
    )

    modelo.eval()
    with torch.no_grad():
        out_c, out_b, out_k = modelo(X_test)
        pred_c = out_c.argmax(dim=1).numpy()
        pred_b = out_b.argmax(dim=1).numpy()
        pred_k = out_k.argmax(dim=1).numpy()
        conf_c = torch.softmax(out_c, dim=1).max(dim=1).values.numpy()
        conf_b = torch.softmax(out_b, dim=1).max(dim=1).values.numpy()
        conf_k = torch.softmax(out_k, dim=1).max(dim=1).values.numpy()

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
            "loss_treino_final": round(float(historico["loss_treino"].iloc[-1]), 4),
            "loss_teste_final": round(float(historico["loss_teste"].iloc[-1]), 4),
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
        f"Loss final — Treino: {historico['loss_treino'].iloc[-1]:.4f} | "
        f"Teste: {historico['loss_teste'].iloc[-1]:.4f}\n"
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
        historico,
        df_test[colunas_csv],
        resumo_linhas,
        por_classe_linhas,
        "\n".join(textos_report),
        specs,
    )


def avaliar_casos_fora_do_treino(modelo: NeuralStylist) -> pd.DataFrame:
    """Testa cenários inéditos / fora das regras para evidenciar limitações honestas (Aula 09)."""
    casos = [
        (32, "male", "Formal", "Lacuna no treino (Calça Social sem regra de calor 'Q')"),
        (32, "female", "Formal", "Lacuna no treino (Formal feminino sem baixo para calor)"),
        (10, "male", "Inverno", "Grupo esquecido (estilo no HTML, mas sem regras no treino)"),
        (28, "female", "Verao", "Grupo esquecido (estilo no HTML, mas sem regras no treino)"),
        (18, "unisex", "Streetwear", "Grupo esquecido (estilo em brain.py, sem regras no treino)"),
        (20, "female", "Y2K", "Grupo esquecido (estilo em brain.py, sem regras no treino)"),
        (-15, "male", "Casual", "Mundo diferente (extrapolação abaixo de -5°C)"),
        (45, "female", "Casual", "Mundo diferente (extrapolação acima de 35°C)"),
        (5, "male", "Esportivo", "Lacuna no treino (Esportivo sem regra 'MF' < 10°C)"),
        (2, "male", "Formal", "Lacuna no treino (Formal sem regra 'MF' < 10°C)"),
    ]

    linhas = []
    modelo.eval()
    for temp, gen, est, tipo_limite in casos:
        with torch.no_grad():
            oc, ob, ok = modelo(preparar_dados_entrada(temp, gen, est))
            pc = ROUPAS_CIMA[oc.argmax(1).item()]
            pb = ROUPAS_BAIXO[ob.argmax(1).item()]
            pk = ROUPAS_CASACO[ok.argmax(1).item()]
            cc = float(torch.softmax(oc, dim=1).max().item() * 100)
            cb = float(torch.softmax(ob, dim=1).max().item() * 100)
            ck = float(torch.softmax(ok, dim=1).max().item() * 100)

        linhas.append({
            "temperatura": temp,
            "genero": gen,
            "estilo": est,
            "tipo_limitacao": tipo_limite,
            "prev_cima": pc,
            "conf_cima_pct": round(cc, 1),
            "prev_baixo": pb,
            "conf_baixo_pct": round(cb, 1),
            "prev_casaco": pk,
            "conf_casaco_pct": round(ck, 1),
        })
    return pd.DataFrame(linhas)


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print("Gerando dataset sintético (seed=42)...")
    df, X = gerar_dataset(N_TENTATIVAS, SEED)
    total_validos = len(df)
    cenarios_unicos = df["cenario_id"].nunique()
    estilos_treinados = sorted(df["estilo"].unique().tolist())

    modelo_ref = NeuralStylist()
    total_params = sum(p.numel() for p in modelo_ref.parameters())
    total_treinaveis = sum(p.numel() for p in modelo_ref.parameters() if p.requires_grad)

    # --- EXPERIMENTO 1: 80/20 ALEATÓRIO (train_test_split) ---
    print("Executando Experimento 1: divisão 80/20 aleatória (train_test_split)...")
    todos_idx = np.arange(total_validos)
    idx_tr_aleat, idx_te_aleat = train_test_split(
        todos_idx, test_size=TEST_SIZE, random_state=SEED, shuffle=True
    )
    modelo_aleat, hist_aleat, df_te_aleat, res_aleat, cls_aleat, txt_aleat, specs_aleat = avaliar_experimento(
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

    # --- EXPERIMENTO 3: LIMITAÇÕES / CASOS FORA DO TREINO ---
    print("Executando Experimento 3: casos fora do treino (limitações)...")
    df_limites = avaliar_casos_fora_do_treino(modelo_aleat)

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
        "n_tentativas": N_TENTATIVAS,
        "n_registros_validos": total_validos,
        "cenarios_unicos": cenarios_unicos,
        "epocas": EPOCHS,
        "learning_rate": LEARNING_RATE,
        "acc_cima_80_20": res_aleat[0]["acuracia_exata"],
        "acc_baixo_80_20": res_aleat[1]["acuracia_exata"],
        "acc_casaco_80_20": res_aleat[2]["acuracia_exata"],
        "look_valido_80_20": res_aleat[0]["look_completo_valido"],
        "acc_cima_sem_leakage": res_grp[0]["acuracia_exata"],
        "acc_baixo_sem_leakage": res_grp[1]["acuracia_exata"],
        "acc_casaco_sem_leakage": res_grp[2]["acuracia_exata"],
        "look_valido_sem_leakage": res_grp[0]["look_completo_valido"],
    }])
    linha_log.to_csv(
        log_path,
        mode="a",
        header=not os.path.exists(log_path),
        index=False,
        encoding="utf-8-sig",
    )

    # --- SALVAR GRÁFICOS PNG ---
    print("Gerando gráficos PNG (matrizes de confusão, perda e comparativo)...")
    for nome_saida, y_true, y_pred, catalogo, _ in specs_aleat:
        plotar_matriz_confusao(
            y_true,
            y_pred,
            catalogo,
            f"Matriz de Confusão — {nome_saida.capitalize()} (Teste 80/20)",
            os.path.join(OUT_DIR, f"matriz_confusao_{nome_saida}.png"),
        )

    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2))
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

    plotar_curva_loss(hist_aleat, os.path.join(OUT_DIR, "curva_treinamento_loss.png"))
    plotar_comparativo(df_resumo, os.path.join(OUT_DIR, "comparativo_metricas.png"))

    # --- SALVAR RELATÓRIO TEXTUAL COMPLETO ---
    cabecalho = (
        f"RELATÓRIO DE AVALIAÇÃO — WARDROBE IA (NeuralStylist)\n"
        f"Data/Hora da execução: {agora}\n"
        f"Seed: {SEED} | Épocas: {EPOCHS} | Learning Rate (Adam): {LEARNING_RATE} | Split: 80% treino / 20% teste\n"
        f"Tentativas geradas: {N_TENTATIVAS} | Registros válidos aproveitados: {total_validos} ({total_validos/N_TENTATIVAS*100:.1f}%)\n"
        f"Combinações únicas (temp, gênero, estilo): {cenarios_unicos}\n"
        f"Estilos presentes no treino ({len(estilos_treinados)}/{len(ESTILOS)}): {', '.join(estilos_treinados)}\n"
        f"Total de parâmetros da rede NeuralStylist: {total_params:,} (treináveis: {total_treinaveis:,})\n"
        f"\nNOTA IMPORTANTE SOBRE ACURÁCIA EXATA vs. ADEQUAÇÃO AO CATÁLOGO:\n"
        f"Quando uma combinação possui 2+ peças válidas (ex.: Casual a 12°C aceita Moletom Hoodie ou Jaqueta Jeans),\n"
        f"train_brain.py sorteia uma aleatoriamente (50%/50%). Logo, a acurácia exata contra o rótulo sorteado\n"
        f"penaliza escolhas igualmente corretas. Por isso reportamos ambas as métricas.\n"
    )
    bloco_limites = (
        f"\n{'='*72}\n"
        f"EXPERIMENTO 3 — CASOS FORA DO TREINO / LIMITAÇÕES (Aula 09)\n"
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
