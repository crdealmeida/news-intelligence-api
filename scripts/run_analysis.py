"""Analisa as notícias do banco e imprime os trend topics.

Uso:
  python scripts/run_analysis.py              # só analisa
  python scripts/run_analysis.py --collect    # coleta e depois analisa
  python scripts/run_analysis.py --date 2026-11-21
"""
import _bootstrap  # noqa: F401
import argparse
from datetime import date

from app.core.logging_config import setup_logging
from app.database.connection import SessionLocal, init_db
from app.services.collection_service import CollectionService
from app.services.trend_service import TrendService
from app.views.trend_view import topic_to_view


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--collect", action="store_true", help="coletar antes de analisar")
    parser.add_argument("--date", type=date.fromisoformat, help="data AAAA-MM-DD (padrão: hoje)")
    args = parser.parse_args()

    setup_logging()
    init_db()
    with SessionLocal() as db:
        if args.collect:
            CollectionService().run(db)
        topics = TrendService().run_analysis(db, args.date)

    if not topics:
        print("Nenhum tópico gerado (sem notícias no período).")
        return
    for topic in topics:
        view = topic_to_view(topic)
        print(f"\n#{view.rank}  {view.title}   [score {view.score} | {view.news_count} matérias | "
              f"{view.sources_count} fontes | {view.category}]")
        print(f"    {view.summary}")
        print(f"    Fontes: {', '.join(view.sources)}")


if __name__ == "__main__":
    main()
