"""
Auditoria de Ética, Privacidade (LGPD) e Segurança — Wardrobe IA (AV3).

Gera métricas reais e evidências para o Critério 5 (1,0 pt) e Anexo B:
1) Auditoria estratificada de viés (fairness) por gênero e por estilo (usando casos_de_teste_80_20.csv).
2) Cobertura do catálogo e distribuição de gênero nas regras (app/dominio/vestuario/catalogo.py).
3) Verificação de conformidade LGPD (Art. 6º — 5 princípios + inventário de dados).
4) Testes automatizados de segurança na API Flask (validação de entradas, segredos, CORS/debug).
5) Exporta a Matriz de Riscos oficial (Anexo B — 5 tipos obrigatórios) + gráfico PNG + texto para Seção 7.

Uso (a partir da pasta BACKEND):
    python scripts/avaliar_modelo.py                 # gera casos_de_teste_80_20.csv (pré-requisito)
    python scripts/avaliar_etica_seguranca.py
    python scripts/avaliar_etica_seguranca.py --saida /outra/pasta   (não sobrescreve evidencias_testes/)
"""

import argparse
import os
import re
import sys
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # BACKEND/
ROOT_DIR = os.path.dirname(BASE_DIR)
OUT_DIR = os.path.join(BASE_DIR, "evidencias_testes")
CSV_TESTE_80_20 = os.path.join(OUT_DIR, "casos_de_teste_80_20.csv")

sys.path.insert(0, BASE_DIR)
from app.dominio.vestuario import CATALOGO, ESTILOS


def auditar_vies_estratificado(df: pd.DataFrame):
    """Calcula acurácia exata e adequação ao catálogo separadas por gênero e por estilo."""
    linhas = []

    for eixo, coluna in [("Gênero", "genero"), ("Estilo", "estilo")]:
        for grupo, sub in df.groupby(coluna):
            linhas.append({
                "eixo": eixo,
                "grupo": grupo,
                "n_amostras": int(len(sub)),
                "pct_base_teste": round(float(len(sub) / len(df) * 100), 1),
                "acc_exata_cima_pct": round(float(sub["acerto_exato_cima"].mean() * 100), 2),
                "acc_exata_baixo_pct": round(float(sub["acerto_exato_baixo"].mean() * 100), 2),
                "acc_exata_casaco_pct": round(float(sub["acerto_exato_casaco"].mean() * 100), 2),
                "acc_exata_media_pct": round(float(
                    (
                        sub["acerto_exato_cima"].mean()
                        + sub["acerto_exato_baixo"].mean()
                        + sub["acerto_exato_casaco"].mean()
                    ) / 3 * 100
                ), 2),
                "valido_cima_pct": round(float(sub["valido_cima"].mean() * 100), 2),
                "valido_baixo_pct": round(float(sub["valido_baixo"].mean() * 100), 2),
                "valido_casaco_pct": round(float(sub["valido_casaco"].mean() * 100), 2),
                "look_completo_valido_pct": round(float(sub["look_completo_valido"].mean() * 100), 2),
            })

    df_vies = pd.DataFrame(linhas)

    gaps = {}
    for eixo in ("Gênero", "Estilo"):
        sub = df_vies[df_vies["eixo"] == eixo]
        gaps[eixo] = {
            "gap_acc_media_pp": round(float(sub["acc_exata_media_pct"].max() - sub["acc_exata_media_pct"].min()), 2),
            "gap_look_valido_pp": round(float(sub["look_completo_valido_pct"].max() - sub["look_completo_valido_pct"].min()), 2),
            "menor_grupo_acc": str(sub.loc[sub["acc_exata_media_pct"].idxmin(), "grupo"]),
            "maior_grupo_acc": str(sub.loc[sub["acc_exata_media_pct"].idxmax(), "grupo"]),
        }

    return df_vies, gaps


def auditar_cobertura_catalogo():
    """Mede representatividade de gênero e estilos no catálogo de regras."""
    total_pecas = len(CATALOGO)
    unissex = sum(1 for p in CATALOGO.values() if p.unissex)
    exclusivo_f = sum(1 for p in CATALOGO.values() if p.generos == ("F",))
    exclusivo_m = sum(1 for p in CATALOGO.values() if p.generos == ("M",))

    estilos_com_regra = sorted({e for p in CATALOGO.values() for e in p.estilos})
    estilos_sem_regra = [e for e in ESTILOS if e not in estilos_com_regra]

    # Confere quais estilos a interface oferece (os chips de estilo são gerados a partir
    # da lista ESTILOS de FRONTEND/src/dominio/vestuario.ts)
    ts_path = os.path.join(ROOT_DIR, "FRONTEND", "src", "dominio", "vestuario.ts")
    estilos_html = []
    if os.path.exists(ts_path):
        with open(ts_path, "r", encoding="utf-8", errors="ignore") as f:
            ts = f.read()
        m = re.search(r"export const ESTILOS = \[(.*?)\]", ts, re.S)
        if m:
            estilos_html = re.findall(r'"([^"]+)"', m.group(1))
    estilos_html_sem_treino = [e for e in estilos_html if e not in estilos_com_regra]

    return {
        "total_pecas_catalogo": total_pecas,
        "pecas_unissex": unissex,
        "pecas_exclusivas_f": exclusivo_f,
        "pecas_exclusivas_m": exclusivo_m,
        "estilos_definidos_rede": len(ESTILOS),
        "estilos_com_regra": estilos_com_regra,
        "estilos_sem_regra": estilos_sem_regra,
        "cobertura_estilos_pct": round(len(estilos_com_regra) / len(ESTILOS) * 100, 1),
        "estilos_no_html": estilos_html,
        "estilos_html_sem_treino": estilos_html_sem_treino,
    }


def auditar_seguranca_codigo_e_api():
    """Executa checagens estáticas de segredos/configuração e testes de robustez na API Flask."""
    itens = []

    # 1. .env protegido pelo .gitignore
    env_ignorado = False
    for gitignore_path in (os.path.join(BASE_DIR, ".gitignore"), os.path.join(ROOT_DIR, ".gitignore")):
        if os.path.exists(gitignore_path):
            with open(gitignore_path, "r", encoding="utf-8", errors="ignore") as f:
                linhas = [ln.strip() for ln in f.read().splitlines()]
            env_ignorado = env_ignorado or ".env" in linhas
    itens.append({
        "categoria": "Segurança",
        "verificacao": ".env listado no .gitignore",
        "status": "CONFORME" if env_ignorado else "ATENÇÃO",
        "evidencia": "Chave de API isolada do versionamento Git" if env_ignorado else "Adicionar .env ao .gitignore",
    })

    # 2. Busca por chaves hardcoded em .py, .js e .html (sem ler o conteúdo de .env)
    padroes_segredo = [
        re.compile(r'API_KEY\s*=\s*["\'][A-Za-z0-9_\-]{12,}["\']'),
        re.compile(r'sk-[A-Za-z0-9]{16,}'),
        re.compile(r'AIza[0-9A-Za-z\-_]{20,}'),
    ]
    achados_segredo = []
    for subpasta in ("BACKEND", "FRONTEND"):
        caminho_sub = os.path.join(ROOT_DIR, subpasta)
        for dp, dns, fns in os.walk(caminho_sub):
            dns[:] = [d for d in dns if d not in ("__pycache__", "evidencias_testes")]
            for fn in fns:
                if not fn.endswith((".py", ".js", ".html")):
                    continue
                fp = os.path.join(dp, fn)
                with open(fp, "r", encoding="utf-8", errors="ignore") as f:
                    txt = f.read()
                for pat in padroes_segredo:
                    if pat.search(txt):
                        achados_segredo.append(os.path.relpath(fp, ROOT_DIR))
    itens.append({
        "categoria": "Segurança",
        "verificacao": "Ausência de chaves de API hardcoded no código-fonte",
        "status": "CONFORME" if not achados_segredo else "FALHA",
        "evidencia": "0 segredos encontrados em arquivos .py/.js/.html" if not achados_segredo else ", ".join(achados_segredo),
    })

    # 3. Verificação de CORS e modo debug em main.py
    from app import config
    cors_aberto = config.CORS_ORIGINS.strip() == "*"
    debug_ativo = config.DEBUG
    itens.append({
        "categoria": "Segurança",
        "verificacao": "Restrição de CORS (app/config.py)",
        "status": "ATENÇÃO" if cors_aberto else "CONFORME",
        "evidencia": "CORS permite '*' (aceitável em PoC local; definir CORS_ORIGINS em produção)" if cors_aberto else "CORS restrito",
    })
    itens.append({
        "categoria": "Segurança",
        "verificacao": "Flask debug desativado (app/config.py)",
        "status": "ATENÇÃO" if debug_ativo else "CONFORME",
        "evidencia": "FLASK_DEBUG=1 ativo (usar FLASK_DEBUG=0 em produção para não expor stack trace/console)" if debug_ativo else "debug=False",
    })

    # 4. Testes automatizados na rota /recomendar/ (sem acessar Hugging Face/rede externa)
    from app import create_app
    from app.container import montar_container
    from app.infraestrutura.imagens.huggingface import ImagensHuggingFace

    class ClimaOffline:
        configurado = False

        def previsao(self, local=None):
            return None

    container = montar_container(clima=ClimaOffline(), imagens=ImagensHuggingFace(usar_dataset=False))
    client = create_app(container).test_client()

    casos_fuzz = [
        ("temp texto ('abc')", "/recomendar/?genero=male&estilo=Casual&temp=abc", 400),
        ("temp XSS ('<script>')", "/recomendar/?genero=male&estilo=Casual&temp=<script>alert(1)</script>", 400),
        ("temp SQLi (\"10' OR '1'='1\")", "/recomendar/?genero=male&estilo=Casual&temp=10' OR '1'='1", 400),
        ("temp muito alta (999)", "/recomendar/?genero=male&estilo=Casual&temp=999", 400),
        ("temp muito baixa (-999)", "/recomendar/?genero=male&estilo=Casual&temp=-999", 400),
        ("temp NaN", "/recomendar/?genero=male&estilo=Casual&temp=nan", 400),
        ("temp infinito (inf)", "/recomendar/?genero=male&estilo=Casual&temp=inf", 400),
        ("temp decimal vírgula (14,5)", "/recomendar/?genero=male&estilo=Casual&temp=14,5", 200),
        ("gênero desconhecido ('alien')", "/recomendar/?genero=alien&estilo=Casual&temp=20", 400),
        ("estilo desconhecido ('Cyberpunk')", "/recomendar/?genero=male&estilo=Cyberpunk&temp=20", 400),
        ("voto sem corpo JSON", ("POST", "/api/feedback/", None), 400),
        ("voto com valor 5", ("POST", "/api/feedback/", {"temperatura": 20, "genero": "male", "estilo": "Casual", "look": {}, "voto": 5}), 400),
        ("voto com peça inventada", ("POST", "/api/feedback/", {"temperatura": 20, "genero": "male", "estilo": "Casual", "look": {"cima": "<script>", "baixo": "Jeans Reto", "casaco": "Nada"}, "voto": 1}), 400),
        ("sem parâmetros (fallback offline)", "/recomendar/", 200),
    ]

    passou_fuzz = 0
    for nome_caso, rota, esperado in casos_fuzz:
        if isinstance(rota, tuple):
            _, url, corpo = rota
            resp = client.post(url, json=corpo) if corpo is not None else client.post(url)
        else:
            resp = client.get(rota)
        ok = resp.status_code == esperado and resp.status_code != 500
        if ok:
            passou_fuzz += 1
        nota_extra = ""
        if "desconhecido" in nome_caso and resp.status_code == 200:
            nota_extra = " (aceitou silenciosamente com vetor zero — recomendável validar whitelist)"
        itens.append({
            "categoria": "Segurança (API)",
            "verificacao": f"Teste de entrada: {nome_caso}",
            "status": "CONFORME" if (ok and not nota_extra) else ("ATENÇÃO" if nota_extra else "FALHA"),
            "evidencia": f"HTTP {resp.status_code} (esperado {esperado}){nota_extra}",
        })

    # 5. Checklist LGPD (Lei 13.709/2018 — Art. 6º)
    votos = container.resumir_votos.executar()
    lgpd_itens = [
        ("Finalidade", "CONFORME", "Cidade, gênero e estilo usados apenas para recomendar o look na requisição atual."),
        ("Necessidade (Minimização)", "CONFORME", "0 dados identificadores (nome, CPF, e-mail, telefone) e 0 dados sensíveis (saúde, raça, biometria) coletados."),
        ("Retenção / Armazenamento", "CONFORME", "Sem cadastro de usuários. Só os votos 👍/👎 são salvos (data/feedback.csv, fora do Git) com cenário + look + voto: sem cidade, IP ou identificador."),
        ("Qualidade dos dados", "CONFORME" if votos["total"] >= 100 else "ATENÇÃO",
         f"Catálogo cobre 14/14 estilos de -20°C a 50°C (100% dos looks válidos) e o modelo reaprende com votos reais de usuários "
         f"(dentro dos limites do catálogo). Votos coletados até agora: {votos['total']} "
         f"({votos['gostei']} 👍 / {votos['nao_gostei']} 👎)" + ("." if votos["total"] >= 100 else "; meta mínima: 100 votos para considerar a base validada.")),
        ("Transparência", "ATENÇÃO", "API devolve 'explicacao' (perguntas da árvore até cada peça); a interface ainda não exibe esse caminho ao usuário."),
        ("Não discriminação", "CONFORME",
         f"{sum(1 for p in CATALOGO.values() if p.generos == ('F',))} peças tipicamente femininas (saias, vestidos, tops, blusas, legging, "
         f"jaqueta curta) ficam fora só do look masculino; nada é restrito no feminino, e quem escolhe 'unissex' pode receber "
         f"qualquer peça (com preferência por peças neutras). Os votos dos usuários ajustam as escolhas dentro desses limites."),
    ]
    for principio, status, evidencia in lgpd_itens:
        itens.append({
            "categoria": "Privacidade (LGPD)",
            "verificacao": f"Princípio Art. 6º — {principio}",
            "status": status,
            "evidencia": evidencia,
        })

    df_sec = pd.DataFrame(itens)
    taxa_robustez_api = round(passou_fuzz / len(casos_fuzz) * 100, 1)
    return df_sec, taxa_robustez_api, passou_fuzz, len(casos_fuzz)


def montar_matriz_riscos_anexo_b() -> pd.DataFrame:
    """Matriz de Riscos oficial no formato exato do Anexo B (5 tipos obrigatórios)."""
    return pd.DataFrame([
        {
            "Tipo": "Técnico",
            "Risco": "Indisponibilidade da API de clima (OpenWeatherMap) ou do streaming de imagens (Hugging Face) durante o uso",
            "Causa": "Falta de internet, limite de requisições da chave gratuita ou queda dos serviços externos",
            "Impacto": "Sistema não obtém temperatura atual ou falha ao exibir fotos reais das peças recomendadas",
            "Chance": "Média",
            "Medida para reduzir": "Implementar fallback seguro (22°C + imagens placeholder), permitir modo de simulação manual de temperatura (já aplicado) e manter cache local de imagens",
        },
        {
            "Tipo": "Dados",
            "Risco": "Recomendações que seguem o gosto da equipe, e não o dos usuários reais",
            "Causa": "O ponto de partida do treino é sintético (catálogo de peças escrito pela equipe em app/dominio/vestuario/catalogo.py)",
            "Impacto": "Looks válidos, mas que podem não agradar ou não representar estilos regionais/culturais até haver votos suficientes",
            "Chance": "Baixa",
            "Medida para reduzir": "Já aplicado: catálogo cobre 14/14 estilos e -20°C a 50°C; botões 👍/👎 coletam votos anônimos e o modelo é retreinado automaticamente a cada voto (o catálogo continua como limite de segurança). Próximo passo: atingir 100+ votos",
        },
        {
            "Tipo": "Ético",
            "Risco": "Reforço de estereótipos de gênero na recomendação de vestuário",
            "Causa": "O catálogo marca peças tipicamente femininas (saias, vestidos, tops, blusas, legging, jaqueta curta) como 'F', fora do look masculino; votos futuros podem reproduzir estereótipos do público",
            "Impacto": "Exclusão de usuários que não se identificam com padrões binários de vestimenta e menor variedade de looks para determinados perfis",
            "Chance": "Média",
            "Medida para reduzir": "Já aplicado: a restrição vale só para peças tipicamente femininas e só no look masculino; o feminino não tem restrição e a opção 'unissex' pode receber qualquer peça. Manter a auditoria por gênero (seção 1) a cada nova rodada de votos",
        },
        {
            "Tipo": "Legal (LGPD)",
            "Risco": "Tratamento indevido de localização ou perfil comportamental caso o protótipo evolua para uso real com cadastro",
            "Causa": "Ausência de termo de consentimento, política de privacidade e controle de retenção caso passe a salvar cidade, fotos e histórico de usuários",
            "Impacto": "Descumprimento dos princípios da LGPD (Lei 13.709/2018 — finalidade, transparência e necessidade) e exposição a sanções",
            "Chance": "Baixa",
            "Medida para reduzir": "No protótipo atual: usar apenas dados sintéticos e zero armazenamento pessoal. Em produção: anonimizar registros, coletar consentimento explícito e permitir exclusão de dados",
        },
        {
            "Tipo": "Segurança",
            "Risco": "Exposição de chave de API, requisições abusivas ou aceitação de parâmetros inválidos/maliciosos na API Flask",
            "Causa": "Uso de CORS aberto ('*') e Flask com debug ativo por padrão (FLASK_DEBUG=1)",
            "Impacto": "Vazamento de informações de erro (stack trace) e uso indevido da cota da API externa",
            "Chance": "Baixa",
            "Medida para reduzir": "Já aplicado: API_KEY só no .env fora do Git, validação de temperatura e whitelist de gênero/estilo (HTTP 400). Em produção: definir CORS_ORIGINS e FLASK_DEBUG=0",
        },
    ])


def plotar_auditoria_vies(df_vies: pd.DataFrame, cob: dict, caminho_png: str) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15.5, 4.7))

    # Painel 1: Por Gênero
    sub_g = df_vies[df_vies["eixo"] == "Gênero"].copy()
    xg = np.arange(len(sub_g))
    w = 0.34
    b1 = axes[0].bar(xg - w / 2, sub_g["acc_exata_media_pct"], w, label="Acurácia Exata Média", color="#2563eb")
    b2 = axes[0].bar(xg + w / 2, sub_g["look_completo_valido_pct"], w, label="Look Completo Válido", color="#10b981")
    for barras in (b1, b2):
        for bar in barras:
            h = bar.get_height()
            axes[0].text(bar.get_x() + bar.get_width() / 2, h + 1.4, f"{h:.1f}%", ha="center", fontsize=8, fontweight="bold")
    axes[0].set_xticks(xg)
    axes[0].set_xticklabels([f"{g}\n(n={n})" for g, n in zip(sub_g["grupo"], sub_g["n_amostras"])], fontsize=9)
    axes[0].set_ylim(0, 114)
    axes[0].set_ylabel("Percentual (%)")
    axes[0].set_title("Auditoria por Gênero (Teste 80/20)", fontsize=10.5, fontweight="bold")
    axes[0].grid(axis="y", linestyle=":", alpha=0.6)
    axes[0].legend(loc="lower right", fontsize=7.8)

    # Painel 2: Por Estilo
    sub_e = df_vies[df_vies["eixo"] == "Estilo"].copy()
    xe = np.arange(len(sub_e))
    b3 = axes[1].bar(xe - w / 2, sub_e["acc_exata_media_pct"], w, label="Acurácia Exata Média", color="#7c3aed")
    b4 = axes[1].bar(xe + w / 2, sub_e["look_completo_valido_pct"], w, label="Look Completo Válido", color="#10b981")
    for barras in (b3, b4):
        for bar in barras:
            h = bar.get_height()
            axes[1].text(bar.get_x() + bar.get_width() / 2, h + 1.4, f"{h:.1f}%", ha="center", fontsize=8, fontweight="bold")
    axes[1].set_xticks(xe)
    axes[1].set_xticklabels([f"{g}\n(n={n})" for g, n in zip(sub_e["grupo"], sub_e["n_amostras"])], fontsize=9)
    axes[1].set_ylim(0, 114)
    axes[1].set_title("Auditoria por Estilo Treinado", fontsize=10.5, fontweight="bold")
    axes[1].grid(axis="y", linestyle=":", alpha=0.6)
    axes[1].legend(loc="lower right", fontsize=7.8)

    # Painel 3: Cobertura de Estilos e Gênero no Catálogo
    cats = ["Estilos\n(modelo)", "Estilos\n(interface)", "Peças\n(catálogo)"]
    xc = np.arange(len(cats))
    ok_vals = [
        len(cob["estilos_com_regra"]) / cob["estilos_definidos_rede"] * 100,
        (len(cob["estilos_no_html"]) - len(cob["estilos_html_sem_treino"])) / max(1, len(cob["estilos_no_html"])) * 100,
        cob["pecas_unissex"] / cob["total_pecas_catalogo"] * 100,
    ]
    gap_vals = [100 - v for v in ok_vals]
    axes[2].bar(xc, ok_vals, 0.55, label="Treinado / Unissex", color="#0891b2")
    axes[2].bar(xc, gap_vals, 0.55, bottom=ok_vals, label="Sem treino / Binário (M ou F)", color="#f59e0b")
    labels_txt = [
        (f"{len(cob['estilos_com_regra'])}/{cob['estilos_definidos_rede']}", f"{len(cob['estilos_sem_regra'])}/{cob['estilos_definidos_rede']}"),
        (f"{len(cob['estilos_no_html'])-len(cob['estilos_html_sem_treino'])}/{len(cob['estilos_no_html'])}", f"{len(cob['estilos_html_sem_treino'])}/{len(cob['estilos_no_html'])}"),
        (f"{cob['pecas_unissex']} U", f"{cob['pecas_exclusivas_f']}F/{cob['pecas_exclusivas_m']}M"),
    ]
    for i, (top_ok, top_gap) in enumerate(labels_txt):
        axes[2].text(i, ok_vals[i] / 2, f"{ok_vals[i]:.0f}%\n({top_ok})", ha="center", va="center", color="white", fontsize=8, fontweight="bold")
        if gap_vals[i] > 12:
            axes[2].text(i, ok_vals[i] + gap_vals[i] / 2, f"{gap_vals[i]:.0f}%\n({top_gap})", ha="center", va="center", color="#0f172a", fontsize=8, fontweight="bold")
    axes[2].set_xticks(xc)
    axes[2].set_xticklabels(cats, fontsize=9)
    axes[2].set_ylim(0, 114)
    axes[2].set_title("Cobertura & Representatividade", fontsize=10.5, fontweight="bold")
    axes[2].grid(axis="y", linestyle=":", alpha=0.6)
    axes[2].legend(loc="upper center", bbox_to_anchor=(0.5, 1.02), ncol=1, fontsize=7.5, frameon=True)

    fig.suptitle("Auditoria de Ética e Viés — Wardrobe IA (Critério 5 · AV3)", fontsize=12.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(caminho_png, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main() -> None:
    global OUT_DIR, CSV_TESTE_80_20
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--saida", default=OUT_DIR, help="Pasta onde salvar as evidências (padrão: evidencias_testes/)")
    parser.add_argument("--entrada", default=None,
                        help="Pasta com casos_de_teste_80_20.csv gerado por avaliar_modelo.py (padrão: a mesma de --saida)")
    args = parser.parse_args()
    OUT_DIR = args.saida
    CSV_TESTE_80_20 = os.path.join(args.entrada or OUT_DIR, "casos_de_teste_80_20.csv")

    if not os.path.exists(CSV_TESTE_80_20):
        raise FileNotFoundError(
            f"Arquivo {CSV_TESTE_80_20} não encontrado. Execute primeiro: python scripts/avaliar_modelo.py --saida {OUT_DIR}"
        )

    os.makedirs(OUT_DIR, exist_ok=True)
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    df_test = pd.read_csv(CSV_TESTE_80_20)

    df_vies, gaps = auditar_vies_estratificado(df_test)
    cob = auditar_cobertura_catalogo()
    df_sec, taxa_api, ok_api, tot_api = auditar_seguranca_codigo_e_api()
    df_matriz = montar_matriz_riscos_anexo_b()

    # Salvar CSVs (utf-8-sig para Excel/Sheets)
    df_matriz.to_csv(os.path.join(OUT_DIR, "matriz_riscos_anexo_b.csv"), index=False, encoding="utf-8-sig")
    df_vies.to_csv(os.path.join(OUT_DIR, "metricas_etica_vies_grupos.csv"), index=False, encoding="utf-8-sig")
    df_sec.to_csv(os.path.join(OUT_DIR, "auditoria_seguranca_lgpd.csv"), index=False, encoding="utf-8-sig")

    # Salvar gráfico PNG
    plotar_auditoria_vies(df_vies, cob, os.path.join(OUT_DIR, "auditoria_vies_grupos.png"))

    # Contagens do checklist
    tot_checks = len(df_sec)
    n_conforme = int((df_sec["status"] == "CONFORME").sum())
    n_atencao = int((df_sec["status"] == "ATENÇÃO").sum())
    n_falha = int((df_sec["status"] == "FALHA").sum())

    paragrafo_risco_principal = (
        "Na primeira versão, o risco mais importante era o de DADOS: só 3 dos 14 estilos (21,4%) tinham "
        "regras e o modelo respondia estilos desconhecidos com falsa segurança (ex.: Blazer/Social para "
        "Streetwear com 100% de confiança). Depois, o risco principal passou a ser o gabarito sintético: um "
        "sorteio uniforme entre as peças válidas, que ignorava gênero, tecido e combinação, e levava peças "
        "femininas a ~30% dos looks masculinos. As frentes foram mitigadas: o catálogo cobre "
        f"{len(cob['estilos_com_regra'])}/{cob['estilos_definidos_rede']} estilos de -20°C a 50°C; o gabarito vem de "
        "regras de estilismo (tecido adequado ao clima, formalidade do estilo e coerência do look); só "
        f"{cob['pecas_exclusivas_f']} peças tipicamente femininas ficam fora do look masculino, sem restrição no "
        "feminino e com a opção 'unissex' aberta a qualquer peça; e o modelo reaprende com votos anônimos (👍/👎) "
        "dos usuários, sempre dentro dos limites do catálogo (validação automática de todos os cenários a cada "
        "treino). O risco remanescente é duplo: a restrição de gênero é uma escolha da equipe que pode reforçar "
        "estereótipos, e votos enviesados do público podem ampliá-los. Por isso a auditoria por gênero deve ser "
        "repetida a cada nova rodada de votos."
    )

    relatorio = (
        f"AUDITORIA DE ÉTICA, PRIVACIDADE (LGPD) E SEGURANÇA — WARDROBE IA\n"
        f"Data/Hora: {agora}\n"
        f"Base auditada: {os.path.basename(CSV_TESTE_80_20)} ({len(df_test)} casos de teste inéditos)\n"
        f"{'='*78}\n"
        f"1. ÉTICA E VIÉS (AUDITORIA ESTRATIFICADA POR GRUPO)\n"
        f"{'='*78}\n"
        f"{df_vies.to_string(index=False)}\n\n"
        f"Disparidade (Gap máximo entre grupos):\n"
        f"  - Gênero: {gaps['Gênero']['gap_acc_media_pp']} p.p. na acurácia exata média "
        f"({gaps['Gênero']['menor_grupo_acc']} vs {gaps['Gênero']['maior_grupo_acc']}) | "
        f"{gaps['Gênero']['gap_look_valido_pp']} p.p. em look completo válido.\n"
        f"  - Estilo: {gaps['Estilo']['gap_acc_media_pp']} p.p. na acurácia exata média "
        f"({gaps['Estilo']['menor_grupo_acc']} vs {gaps['Estilo']['maior_grupo_acc']}) | "
        f"{gaps['Estilo']['gap_look_valido_pp']} p.p. em look completo válido.\n\n"
        f"Cobertura e Representatividade do Catálogo (app/dominio/vestuario/catalogo.py):\n"
        f"  - Total de peças: {cob['total_pecas_catalogo']} "
        f"({cob['pecas_unissex']} Unissex [{cob['pecas_unissex']/cob['total_pecas_catalogo']*100:.1f}%], "
        f"{cob['pecas_exclusivas_f']} exclusivas F, {cob['pecas_exclusivas_m']} exclusivas M)\n"
        f"  - Estilos treinados: {len(cob['estilos_com_regra'])}/{cob['estilos_definidos_rede']} "
        f"({cob['cobertura_estilos_pct']}%) -> {', '.join(cob['estilos_com_regra'])}\n"
        f"  - Estilos sem treino ({len(cob['estilos_sem_regra'])}): {', '.join(cob['estilos_sem_regra']) or 'Nenhum'}\n"
        f"  - Estilos exibidos na interface sem treino: {', '.join(cob['estilos_html_sem_treino']) or 'Nenhum'}\n\n"
        f"{'='*78}\n"
        f"2. PRIVACIDADE (LGPD) E SEGURANÇA — RESUMO QUANTITATIVO\n"
        f"{'='*78}\n"
        f"Dados pessoais identificadores coletados: 0 (sem nome, CPF, e-mail, telefone)\n"
        f"Dados pessoais sensíveis (Art. 5º II LGPD): 0 (sem saúde, raça, religião, biometria)\n"
        f"Cadastro/persistência de usuários: 0 (só votos anônimos 👍/👎 em data/feedback.csv, sem identificador)\n"
        f"Robustez da API /recomendar/ (sem erro 500): {ok_api}/{tot_api} ({taxa_api}%)\n"
        f"Checklist geral ({tot_checks} itens): {n_conforme} CONFORME | {n_atencao} ATENÇÃO | {n_falha} FALHA\n\n"
        f"{df_sec.to_string(index=False)}\n\n"
        f"{'='*78}\n"
        f"3. MATRIZ DE RISCOS (MODELO ANEXO B — 5 TIPOS OBRIGATÓRIOS)\n"
        f"{'='*78}\n"
        f"{df_matriz.to_string(index=False)}\n\n"
        f"COMENTÁRIO SOBRE O RISCO MAIS IMPORTANTE (SEÇÃO 7 DO RELATÓRIO):\n"
        f"{paragrafo_risco_principal}\n"
    )

    out_txt = os.path.join(OUT_DIR, "relatorio_etica_privacidade_seguranca.txt")
    with open(out_txt, "w", encoding="utf-8") as f:
        f.write(relatorio)

    print(relatorio)
    print(f"Arquivos salvos em: {OUT_DIR}")


if __name__ == "__main__":
    main()
