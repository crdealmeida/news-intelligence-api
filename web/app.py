"""Interface web (Flask) para os trend topics da News Intelligence API.

Com a API rodando (uvicorn app.main:app), execute na raiz do projeto:
    python -m web.app        ->  http://localhost:5000
"""
import os
import re
import unicodedata
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Optional, Tuple

import httpx
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

API_URL = os.getenv("NEWS_API_URL", "http://localhost:8000").rstrip("/")
BRT = timezone(timedelta(hours=-3))
WEEKDAYS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
MONTHS = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
          "setembro", "outubro", "novembro", "dezembro"]

app = Flask(__name__)
app.secret_key = os.getenv("WEB_SECRET_KEY", "dev-only-change-me")


@app.template_filter("slug")
def slug(value: str) -> str:
    text = unicodedata.normalize("NFKD", value or "geral").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


@app.template_filter("data_pt")
def data_pt(value: date) -> str:
    return f"{WEEKDAYS[value.weekday()]}, {value.day} de {MONTHS[value.month - 1]} de {value.year}"


def parse_date(raw: Optional[str]) -> Optional[date]:
    try:
        return date.fromisoformat(raw) if raw else None
    except ValueError:
        return None


def fetch_trends(day: Optional[date]) -> Tuple[Optional[dict], Optional[str]]:
    path = f"/trends/{day.isoformat()}" if day else "/trends/today"
    try:
        response = httpx.get(API_URL + path, timeout=15)
        response.raise_for_status()
        return response.json(), None
    except httpx.ConnectError:
        return None, (f"Não foi possível conectar à API em {API_URL}. "
                      "Inicie-a com: uvicorn app.main:app --reload")
    except httpx.HTTPError as exc:
        return None, f"A API respondeu com erro: {exc}"


@app.get("/")
def index():
    data, error = fetch_trends(parse_date(request.args.get("date")))
    today = datetime.now(BRT).date()
    ctx = {"error": error, "topics": [], "categories": [], "day": today, "today": today,
           "prev_day": None, "next_day": None, "stats": {}}
    if data:
        day = date.fromisoformat(data["date"])
        topics = data["topics"]
        ctx.update(
            topics=topics, day=day,
            prev_day=(day - timedelta(days=1)).isoformat(),
            next_day=(day + timedelta(days=1)).isoformat() if day < today else None,
            categories=sorted({t["category"] for t in topics if t.get("category")}),
            stats={
                "topics": len(topics),
                "articles": sum(t["news_count"] for t in topics),
                "sources": len({s for t in topics for s in t["sources"]}),
            },
        )
    return render_template("index.html", **ctx)


@app.post("/atualizar")
def atualizar():
    try:
        response = httpx.post(f"{API_URL}/analysis/run", params={"collect": "true"}, timeout=600)
        response.raise_for_status()
        flash(f"Análise concluída: {response.json().get('total_topics', 0)} assuntos identificados.", "ok")
    except httpx.ConnectError:
        flash("API indisponível. Inicie-a com: uvicorn app.main:app --reload", "erro")
    except httpx.HTTPError as exc:
        flash(f"Falha ao atualizar: {exc}", "erro")
    return redirect(url_for("index"))

@app.get("/atualizar")
def atualizar_get():
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("WEB_PORT", "5000")), debug=True)
