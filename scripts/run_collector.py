"""Coleta as notícias das fontes ativas.   Uso:  python scripts/run_collector.py"""
import _bootstrap  # noqa: F401
import json

from app.core.logging_config import setup_logging
from app.database.connection import SessionLocal, init_db
from app.services.collection_service import CollectionService


def main() -> None:
    setup_logging()
    init_db()
    with SessionLocal() as db:
        stats = CollectionService().run(db)
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
