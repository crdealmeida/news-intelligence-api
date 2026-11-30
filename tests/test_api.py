"""Testes dos endpoints (FastAPI TestClient)."""
from datetime import timedelta

from fastapi.testclient import TestClient

from app.collectors.base import RawArticle
from app.main import app
from app.repositories.news_repository import NewsRepository
from app.utils.date_utils import utcnow

client = TestClient(app)


def _seed(db):
    now = utcnow()
    rows = [
        ("A", "Governo anuncia novo pacote de medidas econômicas", "Medidas para estimular a economia."),
        ("B", "Ministério divulga medidas para estimular a economia", "Pacote econômico com crédito."),
        ("C", "Seleção brasileira vence amistoso por 2 a 0", "A seleção venceu o amistoso."),
    ]
    NewsRepository(db).add_many(
        [RawArticle(t, f"https://x.test/{i}", s, "Geral", c, now - timedelta(hours=i), 0.8)
         for i, (s, t, c) in enumerate(rows)]
    )


def test_health(db):
    body = client.get("/health").json()
    assert body["status"] == "ok" and body["database"] is True


def test_trends_today_vazio(db):
    body = client.get("/trends/today").json()
    assert body["total_topics"] == 0 and body["message"]


def test_fluxo_analise_e_consulta(db):
    _seed(db)
    run = client.post("/analysis/run", params={"collect": False}).json()
    assert run["status"] == "success" and run["total_topics"] >= 2

    trends = client.get("/trends/today").json()
    assert trends["total_topics"] == run["total_topics"]
    first = trends["topics"][0]
    assert {"rank", "title", "summary", "score", "sources", "articles"} <= set(first)

    news = client.get("/news", params={"limit": 10}).json()
    assert news["total"] == 3


def test_data_invalida_retorna_422(db):
    assert client.get("/trends/abc").status_code == 422
