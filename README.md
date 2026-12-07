# Wardrobe IA

Recomendação de looks com base no clima, usando Árvores de Decisão (scikit-learn) servidas por uma API Flask.

## Como o modelo funciona

- **Entrada:** temperatura + gênero + estilo (gênero e estilo viram colunas 0/1, o "one-hot").
- **Gabarito:** os exemplos de treino são gerados a partir das regras de `app/ml/regras.py`.
- **Modelo:** três `DecisionTreeClassifier`, uma árvore para cada parte do look (cima, baixo e casaco), com `min_samples_leaf=50`, treinadas com 60 mil exemplos.
- **Gênero:** nenhuma peça é restrita por gênero no catálogo. Diferenças por gênero só aparecem se os votos dos usuários indicarem.
- **Aprendizado com usuários:** os botões 👍/👎 da interface enviam votos anônimos para `POST /api/feedback/` (salvos em `BACKEND/data/feedback.csv`, fora do Git). Cada voto aumenta ou diminui a chance de a peça ser a "resposta certa" daquele cenário no treino, e o modelo é retreinado em segundo plano (~1,5 s). O catálogo continua como limite: o voto nunca faz o modelo sugerir uma peça inválida.
- **Cobertura:** os 14 estilos x 3 gêneros x -20°C a 50°C. Ao treinar, o modelo é conferido em todos os 2.982 cenários possíveis (`validar_todos_cenarios`).
- **Por que árvore?** Dá para ler o que ela aprendeu. A API devolve `explicacao` (as perguntas que a árvore fez até cada peça) e `scripts/visualizar_arvore.py` gera o desenho do topo de cada árvore, as regras completas em texto e exemplos de decisão.

## Estrutura

```
BACKEND/
├── main.py                  # entrypoint (python main.py / gunicorn main:app)
├── requirements.txt
├── .env.example             # copie para .env e preencha API_KEY
├── app/
│   ├── __init__.py          # create_app(): Flask, CORS e blueprints
│   ├── config.py            # caminhos e variáveis de ambiente
│   ├── ml/
│   │   ├── modelo.py        # Estilista (3 árvores), catálogos de peças, encoding da entrada
│   │   ├── regras.py        # catálogo de regras (gera o gabarito do treino)
│   │   └── treino.py        # treinamento -> models/estilista_arvore.joblib
│   ├── services/
│   │   ├── clima.py         # OpenWeatherMap
│   │   ├── estilista.py     # carrega o modelo (lazy), inferência e retreino automático
│   │   ├── feedback.py      # valida e salva votos; converte votos em pesos de treino
│   │   └── imagens.py       # fotos do dataset Hugging Face + fallback
│   └── routes/
│       ├── recomendacoes.py # GET  /recomendar/
│       ├── clima.py         # GET  /api/clima/
│       ├── roupas.py        # GET/POST /api/clothes/
│       └── feedback.py      # GET/POST /api/feedback/ (votos 👍/👎)
├── models/                  # modelo treinado (.joblib), gerado no 1º uso; fora do Git
├── scripts/                 # avaliação do modelo e auditoria ética/segurança
└── evidencias_testes/       # saídas dos scripts (CSV, PNG, TXT)
FRONTEND/                    # HTML/JS estático (consome a API em :5000)
```

## Como rodar

```bash
cd BACKEND
python -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # preencha API_KEY
.venv/bin/python main.py      # http://127.0.0.1:5000
```

Depois abra `FRONTEND/index.html` no navegador.

Outros comandos (a partir de `BACKEND/`):

```bash
.venv/bin/python -m app.ml.treino              # retreina o modelo
.venv/bin/python scripts/avaliar_modelo.py     # métricas 80/20 (use --saida PASTA para não sobrescrever)
.venv/bin/python scripts/visualizar_arvore.py  # figuras + regras da árvore (para os slides)
.venv/bin/python scripts/avaliar_etica_seguranca.py
```
