# Wardrobe IA

Recomendação de looks com base no clima, usando Árvores de Decisão (scikit-learn) servidas por uma API Flask.

## Como o modelo funciona

- **Entrada:** temperatura + gênero + estilo (gênero e estilo viram colunas 0/1, o "one-hot").
- **Catálogo** (`app/dominio/vestuario/catalogo.py`): diz o que *pode* ser usado. Cada peça tem gênero, faixas de clima, estilos, **tecido**, **aquecimento** (1 = fresca a 5 = muito quente) e **formalidade** (1 = esportiva a 5 = social).
- **Regras de estilismo** (`app/dominio/vestuario/estilismo.py`): dizem qual look é *melhor* entre os válidos. Pontuam tecido adequado à temperatura (linho no calor, lã no frio), formalidade do estilo, coerência entre as peças (nada de camisa social com bermuda, nem jeans com jeans com jeans) e, no unissex, preferência por peças neutras.
- **Gabarito:** para cada cenário sorteado, o look de treino é sorteado com chance proporcional à pontuação de estilismo: o melhor look sai quase sempre, e looks quase tão bons aparecem às vezes.
- **Modelo:** três `DecisionTreeClassifier` **encadeadas**, com `min_samples_leaf=50` e 60 mil exemplos. A árvore de cima escolhe a parte de cima, a de baixo também vê o aquecimento, a formalidade e se a peça de cima é jeans, e a do casaco vê as duas peças. Assim as árvores aprendem combinações, não só peças soltas.
- **Catálogo como trava:** entre as peças da folha, fica a mais provável que o catálogo permite no cenário. Sem a trava, as árvores já erram o gênero em só 1 dos 994 looks masculinos possíveis; com ela, em nenhum.
- **Gênero:** saias, vestidos, tops, blusas, legging e jaqueta curta são peças `F` e nunca aparecem no look masculino. Nada é restrito no feminino, e quem escolhe "unissex" pode receber qualquer peça.
- **Aprendizado com usuários:** os botões 👍/👎 da interface enviam votos anônimos para `POST /api/feedback/` (salvos em `BACKEND/data/feedback.csv`, fora do Git). Cada voto soma ou tira pontos de estilismo da peça naquele cenário, e o modelo é retreinado em segundo plano (~1,5 s). O catálogo continua como limite: o voto nunca faz o modelo sugerir uma peça inválida.
- **Cobertura:** os 14 estilos x 3 gêneros x -20°C a 50°C. Ao treinar, o modelo é conferido em todos os 2.982 cenários possíveis (`validar_todos_cenarios`). `concordancia_com_estilista` mede em quantos deles as árvores escolhem exatamente o look de maior pontuação.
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
│   │   ├── vestuario/             # cenario.py, catalogo.py (peças), estilismo.py (melhor look), look.py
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
.venv/bin/pip install -r requirements-dev.txt   # API + scripts e testes (só a API: requirements.txt)
cp .env.example .env          # preencha WEATHERAPI_KEY (ou API_KEY)
.venv/bin/python scripts/baixar_fotos.py   # uma vez: fotos das peças (~13 MB, ver abaixo)
.venv/bin/python main.py      # desenvolvimento: http://127.0.0.1:5000 (recarrega ao salvar)
.venv/bin/gunicorn main:app   # produção: mesma porta, sem modo debug
```

Em produção, use o Gunicorn em vez do `python main.py`. A configuração fica em `BACKEND/gunicorn.conf.py`, que o Gunicorn lê sozinho quando roda a partir de `BACKEND/`. Ela usa **1 processo com 8 threads** (ajuste com `GUNICORN_THREADS`), não vários processos: o modelo retreinado e as peças cadastradas ficam na memória do processo, e com vários processos cada um teria a sua cópia. `HOST` e `PORT` vêm do `.env`.

### Fotos das peças

As fotos vêm do dataset [deadprogram/clothes-with-class](https://huggingface.co/datasets/deadprogram/clothes-with-class) (20 mil fotos, ~5 GB). Em vez de baixar tudo, `scripts/baixar_fotos.py` lê só o texto do dataset e escolhe, para cada peça e gênero, as fotos cuja descrição corresponde à peça (ex.: *pleated* para Saia Plissada, *bomber* para Jaqueta Bomber). As regras ficam em `app/infraestrutura/imagens/categorias.py`. Entre as fotos da peça, o script também garante algumas para cada estilo (`app/infraestrutura/imagens/visual.py`): pela descrição, cada foto ganha traços visuais (lisa, estampada, babados, brilho, rasgado, alfaiataria...), e cada estilo prefere uns e evita outros. Assim, no look Formal a Saia Mídi aparece lisa, e no Vintage, estampada. O índice guarda com quais estilos cada foto combina, e a API escolhe a foto pelo gênero e depois pelo estilo do look. As fotos são reduzidas e salvas em `BACKEND/data/fotos/` (fora do Git), com a origem de cada uma em `creditos.json`, e a API as serve em `/fotos/...` na hora, sem rede.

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
.venv/bin/python -m pytest                    # testes automatizados (~5 s)
.venv/bin/python scripts/treinar_modelo.py    # retreina o modelo (--sem-votos: só o catálogo)
.venv/bin/python scripts/baixar_fotos.py       # refaz o cache de fotos (--por-estilo N, --por-peca N, --atualizar-indice)
.venv/bin/python scripts/avaliar_modelo.py     # métricas 80/20 (use --saida PASTA para não sobrescrever)
.venv/bin/python scripts/visualizar_arvore.py  # figuras + regras da árvore (para os slides)
.venv/bin/python scripts/avaliar_etica_seguranca.py
```

## Deploy na Vercel

Publicado em dois projetos da Vercel:

| Projeto | Pasta | Endereço |
|---|---|---|
| `wardrobe-ia` (site, Vite) | `FRONTEND/` | https://wardrobe-ia.vercel.app |
| `wardrobe-ia-api` (API, Flask) | `BACKEND/` | https://wardrobe-ia-api.vercel.app |

**Automático:** o workflow `.github/workflows/ci-deploy.yml` roda os testes da API e o build do site em todo PR e push; a cada push na `main` ele publica a API e depois o site (precisa do segredo `VERCEL_TOKEN` no repositório). As fotos das peças ficam no cache do GitHub Actions e só são baixadas de novo quando o cache expira ou o catálogo muda. Também dá para disparar à mão em *Actions > CI e deploy > Run workflow*.

**Manual:** rode a partir de cada pasta (precisa de `npx vercel login` uma vez):

```bash
cd BACKEND  && npx vercel deploy --prod   # API
cd FRONTEND && npx vercel deploy --prod   # site
```

- **API:** `BACKEND/vercel.json` declara o Flask (`main:app`), `.python-version` fixa o Python 3.14 e o `requirements.txt` tem só o que a API usa (a função da Vercel tem limite de 500 MB). O `.vercelignore` deixa `.env`, `.venv`, testes, scripts e votos locais fora do upload; as fotos de `data/fotos/` sobem junto (rode `scripts/baixar_fotos.py` antes do 1º deploy).
- **Variáveis da API na Vercel:** `WEATHERAPI_KEY`, `MODEL_PATH=/tmp/estilista_arvore.joblib`, `FEEDBACK_PATH=/tmp/feedback.csv`, `USAR_DATASET_IMAGENS=0` e `FLASK_DEBUG=0`. Na Vercel só `/tmp` aceita escrita: a API treina o modelo na 1ª requisição (~3 s) e o guarda lá.
- **Variável do site:** `VITE_API_URL=https://wardrobe-ia-api.vercel.app`, lida no build.
- **Limite:** a API roda como função serverless, então votos 👍/👎, o modelo retreinado e as roupas cadastradas ficam só na memória e no `/tmp` da instância e se perdem quando ela é reciclada. Para guardar de vez, seria preciso um banco de dados (ou rodar a API num servidor contínuo com o Gunicorn).
