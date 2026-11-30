"""Configuração dos testes: usa um banco SQLite temporário, nunca o data/news.db."""
import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp()) / "test_news.db"
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.as_posix()}"
os.environ["OPENAI_API_KEY"] = ""  # força o resumo extrativo nos testes
os.environ["SCHEDULER_ENABLED"] = "false"
os.environ["MIN_SOURCES_PER_TOPIC"] = "1"  # os testes usam poucos portais; o filtro tem teste próprio

import pytest  # noqa: E402

from app.database.connection import Base, SessionLocal, engine  # noqa: E402
from app import models  # noqa: E402,F401


@pytest.fixture()
def db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
