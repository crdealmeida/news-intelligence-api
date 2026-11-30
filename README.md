# News Intelligence API

API em Python (FastAPI) que coleta notícias de portais pré-configurados, identifica os
**assuntos mais comentados do dia (trend topics)** e devolve, para cada um, um título e um
resumo curto e objetivo, com as fontes e os links originais.

## Como funciona

```
sources.json → coleta (RSS/API) → limpeza → deduplicação → SQLite
            → agrupamento (TF-IDF + scikit-learn) → ranking (pandas) → resumo → /trends/today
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
* Para trocar o TF-IDF por similaridade semântica: `pip install sentence-transformers` e
  `EMBEDDING_BACKEND=sbert`.
