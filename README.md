# Wardrobe IA

Recomendação de looks com base no clima, usando Árvores de Decisão (scikit-learn) servidas por uma API Flask.

## Como o modelo funciona

- **Entrada:** temperatura + gênero + estilo (gênero e estilo viram colunas 0/1, o "one-hot").
- **Gabarito:** os exemplos de treino são gerados a partir do catálogo de peças (`app/dominio/vestuario/catalogo.py`).
- **Modelo:** três `DecisionTreeClassifier`, uma árvore para cada parte do look (cima, baixo e casaco), com `min_samples_leaf=50`, treinadas com 60 mil exemplos.
- **Gênero:** nenhuma peça é restrita por gênero no catálogo. Diferenças por gênero só aparecem se os votos dos usuários indicarem.
- **Aprendizado com usuários:** os botões 👍/👎 da interface enviam votos anônimos para `POST /api/feedback/` (salvos em `BACKEND/data/feedback.csv`, fora do Git). Cada voto aumenta ou diminui a chance de a peça ser a "resposta certa" daquele cenário no treino, e o modelo é retreinado em segundo plano (~1,5 s). O catálogo continua como limite: o voto nunca faz o modelo sugerir uma peça inválida.
- **Cobertura:** os 14 estilos x 3 gêneros x -20°C a 50°C. Ao treinar, o modelo é conferido em todos os 2.982 cenários possíveis (`validar_todos_cenarios`).
- **Por que árvore?** Dá para ler o que ela aprendeu. A API devolve `explicacao` (as perguntas que a árvore fez até cada peça) e `scripts/visualizar_arvore.py` gera o desenho do topo de cada árvore, as regras completas em texto e exemplos de decisão.

## Arquitetura (Domain-Driven Design)

O backend é dividido em camadas. As dependências sempre apontam **para dentro**: o domínio não conhece Flask, scikit-learn, arquivos ou APIs externas. Quando precisa de algo de fora, ele declara uma *porta* (um `Protocol`) e a infraestrutura a implementa. O teste `tests/test_arquitetura.py` falha se alguma camada importar o que não deve.

```
interfaces (HTTP) ──▶ aplicação (casos de uso) ──▶ domínio ◀── infraestrutura
                                                     ▲
                       container.py liga cada porta à sua implementação
```

| Camada | O que faz | Exemplos |
|---|---|---|
| `dominio/` | Regras de negócio puras | `Cenario`, `FaixaClima`, catálogo de `Peca`s, `Look`, `Voto`; portas `Estilista`, `ProvedorClima`, `ProvedorImagens`, `RepositorioVotos` |
| `aplicacao/` | Casos de uso: orquestram domínio e portas | `RecomendarLook`, `RegistrarVoto`, `TreinarEstilista`, `ConsultarClima`, `CadastrarRoupa` |
| `infraestrutura/` | Detalhes técnicos que implementam as portas | árvores do scikit-learn, joblib, votos em CSV, OpenWeatherMap, Hugging Face |
| `interfaces/http/` | Traduz HTTP ↔ caso de uso e erros do domínio → HTTP 400 | rotas Flask |
| `container.py` | Raiz de composição: escolhe as implementações | `montar_container(clima=ClimaFalso())` nos testes |

```
BACKEND/
├── main.py                        # entrypoint (python main.py / gunicorn main:app)
├── requirements.txt / requirements-dev.txt
├── .env.example                   # copie para .env e preencha API_KEY
├── app/
│   ├── config.py                  # caminhos e variáveis de ambiente
│   ├── container.py               # raiz de composição (injeção de dependências)
│   ├── dominio/
│   │   ├── erros.py               # CenarioInvalido, VotoInvalido
│   │   ├── vestuario/             # cenario.py, catalogo.py (peças e regras), look.py
│   │   ├── recomendacao/portas.py # Estilista, ProvedorClima, ProvedorImagens
│   │   ├── feedback/              # voto.py (Voto, saldo_por_peca), repositorio.py
│   │   └── guarda_roupa/          # Roupa, RepositorioRoupas
│   ├── aplicacao/                 # recomendar_look, votos, treinar_estilista, clima, guarda_roupa
│   ├── infraestrutura/
│   │   ├── ml/                    # arvores.py (3 árvores), treino.py, repositorio_modelo.py,
│   │   │                          # estilista_sklearn.py (carrega sob demanda + retreino em thread)
│   │   ├── persistencia/          # votos_csv.py, roupas_memoria.py
│   │   ├── clima/openweather.py
│   │   └── imagens/               # categorias.py (peça -> foto), cache_local.py, huggingface.py
│   └── interfaces/http/           # recomendacoes, clima, feedback, roupas (+ create_app)
├── tests/                         # pytest: domínio, casos de uso, modelo, API e arquitetura
├── models/                        # modelo treinado (.joblib), gerado no 1º uso; fora do Git
├── scripts/                       # treino manual, avaliação do modelo, auditoria ética/segurança
└── evidencias_testes/             # saídas dos scripts (CSV, PNG, TXT)
FRONTEND/                          # Vite + TypeScript + Tailwind (consome a API em :5000)
├── index.html / cadastro.html
└── src/
    ├── dominio/                   # vestuario.ts (gêneros, estilos, faixa de temperatura), clima.ts
    ├── infraestrutura/api/        # cliente.ts (fetch tipado) e contratos.ts (formato das respostas)
    └── interface/                 # componentes/, paginas/ (home e cadastro), estilos
```

## Como rodar

```bash
cd BACKEND
python -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # preencha API_KEY
.venv/bin/python scripts/baixar_fotos.py   # uma vez: fotos das peças (~15 MB, ver abaixo)
.venv/bin/python main.py      # http://127.0.0.1:5000
```

### Fotos das peças

As fotos vêm do dataset [deadprogram/clothes-with-class](https://huggingface.co/datasets/deadprogram/clothes-with-class) (20 mil fotos, ~5 GB). Em vez de baixar tudo, `scripts/baixar_fotos.py` lê só o texto do dataset e escolhe, para cada peça e gênero, as fotos cuja descrição corresponde à peça (ex.: *pleated* para Saia Plissada, *bomber* para Jaqueta Bomber). As regras ficam em `app/infraestrutura/imagens/categorias.py`. As fotos são reduzidas e salvas em `BACKEND/data/fotos/` (fora do Git), com a origem de cada uma em `creditos.json`, e a API as serve em `/fotos/...` na hora, sem rede.

Sem o cache, o app continua funcionando: busca a foto direto no Hugging Face (lento, 5 a 15 s por peça) ou mostra uma imagem de reserva.

Em outro terminal, o frontend (precisa de Node 20+):

```bash
cd FRONTEND
npm install
npm run dev                   # http://localhost:5173
```

`npm run build` confere os tipos e gera a versão de produção em `FRONTEND/dist/`. Para apontar para outra API, copie `FRONTEND/.env.example` para `FRONTEND/.env` e mude `VITE_API_URL`.

Outros comandos (a partir de `BACKEND/`):

```bash
.venv/bin/pip install -r requirements-dev.txt  # uma vez, para os testes
.venv/bin/python -m pytest                    # testes automatizados (~5 s)
.venv/bin/python scripts/treinar_modelo.py    # retreina o modelo (--sem-votos: só o catálogo)
.venv/bin/python scripts/baixar_fotos.py       # refaz o cache de fotos (--por-peca N, --atualizar-indice)
.venv/bin/python scripts/avaliar_modelo.py     # métricas 80/20 (use --saida PASTA para não sobrescrever)
.venv/bin/python scripts/visualizar_arvore.py  # figuras + regras da árvore (para os slides)
.venv/bin/python scripts/avaliar_etica_seguranca.py
```
