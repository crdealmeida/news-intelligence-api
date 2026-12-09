# News Intelligence API

API em Python (FastAPI) que coleta notícias de portais pré-configurados, identifica os
**assuntos mais comentados do dia (trend topics)** e devolve, para cada um, um título e um
resumo curto e objetivo, com as fontes e os links originais.

## Como funciona

```
sources.json → coleta (RSS/API) → limpeza → deduplicação → SQLite
            → agrupamento (TF-IDF ou embeddings semânticos) → ranking (pandas) → resumo → /trends/today
```

* **Agrupamento:** matérias sobre o mesmo fato viram um único tópico.
* **Ranking (0-100):** fontes distintas 35% · recência 30% · volume 20% · destaque nos feeds 15%.
* **Resumo:** com `OPENAI_API_KEY` usa IA (baseada só nas matérias coletadas); sem chave usa
  um resumo extrativo local — a aplicação funciona offline.

## Arquitetura (MVC)

| Camada | Pasta | Papel |
|---|---|---|
| Model | `app/models`, `app/repositories`, `app/database` | tabelas e acesso a dados |
| View | `app/views` | formato JSON de saída (Pydantic) |
| Controller | `app/controllers` | endpoints HTTP |
| Serviços/Domínio | `app/services`, `app/collectors`, `app/processors` | regras de negócio |
| Infra | `app/config`, `app/core`, `app/utils` | configuração, logs, agendador |

## Executando (Windows / PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
copy .env.example .env
python scripts/check_sources.py        # valida os feeds do sources.json
python scripts/run_analysis.py --collect
uvicorn app.main:app --reload          # http://localhost:8000/docs
```

Sem internet? `python scripts/seed_demo.py` e depois `python scripts/run_analysis.py`.

## Interface web (Flask)

**Atalho para quem não usa terminal:** dê duplo clique em `iniciar.bat`. Ele prepara o ambiente na
primeira vez, liga a API e a interface e abre o navegador. Para encerrar, use `parar.bat`.

Painel simples para ler os assuntos do dia. Use dois terminais, na raiz do projeto:

```powershell
uvicorn app.main:app --reload     # terminal 1: API em http://localhost:8000
python -m web.app                 # terminal 2: interface em http://localhost:5000
```

* Um card por assunto: categoria, relevância, resumo, fontes e links das matérias originais.
* Filtro por categoria, navegação entre datas e botão **Atualizar notícias** (coleta e analisa).
* Variáveis (opcionais, no `.env`): `NEWS_API_URL`, `WEB_PORT`, `WEB_SECRET_KEY`.
* O servidor do Flask roda em modo de desenvolvimento: use apenas localmente.

## Endpoints

| Método | Rota | Função |
|---|---|---|
| GET | `/trends/today` | trend topics do dia |
| GET | `/trends/{AAAA-MM-DD}` | trend topics de uma data |
| POST | `/analysis/run?collect=true&background=false` | coleta e analisa agora |
| GET | `/news` | notícias coletadas (filtros: hours, source, category, limit, offset) |
| GET | `/health` | disponibilidade |

## Testes

```powershell
pip install -r requirements-dev.txt
pytest
```

## Observações

* Use apenas feeds/APIs permitidos pelos termos de cada portal. O banco guarda título, link e
  um trecho curto (`MAX_CONTENT_CHARS`), não a matéria completa.
* `MIN_SOURCES_PER_TOPIC` (padrão 2): só vira tópico o assunto coberto por 2+ portais.
* A categoria do tópico vem do assunto (palavras-chave em `app/processors/categorizer.py`); se nada
  for reconhecido, usa a categoria da fonte.
* Ajuste `CLUSTER_DISTANCE_THRESHOLD` (0.7–0.9): menor = grupos mais rígidos, maior = mais fusão.
* Para agrupar por significado (em vez de palavras): `pip install sentence-transformers`, depois
  `EMBEDDING_BACKEND=sbert` e `CLUSTER_DISTANCE_THRESHOLD=0.45` no `.env`. A primeira execução baixa
  o modelo (~470 MB); depois, `HF_HUB_OFFLINE=1` evita consultas ao Hugging Face.
