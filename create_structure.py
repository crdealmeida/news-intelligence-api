#!/usr/bin/env python
"""Cria a estrutura MVC do News Intelligence API sem sobrescrever arquivos existentes."""
from argparse import ArgumentParser
from pathlib import Path

DIRECTORIES = [
    "app", "app/config", "app/models", "app/views", "app/controllers",
    "app/services", "app/repositories", "app/collectors", "app/processors",
    "app/database", "app/core", "app/utils", "tests", "scripts", "data", "logs"
]
FILES = [
    "app/__init__.py", "app/main.py",
    "app/config/__init__.py", "app/config/settings.py", "app/config/sources.json",
    "app/models/__init__.py", "app/models/news.py", "app/models/topic.py",
    "app/views/__init__.py", "app/views/news_view.py", "app/views/trend_view.py",
    "app/controllers/__init__.py", "app/controllers/news_controller.py",
    "app/controllers/trend_controller.py",
    "app/services/__init__.py", "app/services/collection_service.py",
    "app/services/trend_service.py", "app/services/ai_service.py",
    "app/repositories/__init__.py", "app/repositories/news_repository.py",
    "app/repositories/topic_repository.py",
    "app/collectors/__init__.py", "app/collectors/rss_collector.py",
    "app/collectors/api_collector.py", "app/collectors/web_collector.py",
    "app/processors/__init__.py", "app/processors/cleaner.py",
    "app/processors/deduplicator.py", "app/processors/clustering.py",
    "app/processors/ranking.py",
    "app/database/__init__.py", "app/database/connection.py",
    "app/core/__init__.py", "app/core/exceptions.py", "app/core/logging_config.py",
    "app/utils/__init__.py",
    "tests/__init__.py", "tests/test_collectors.py", "tests/test_services.py",
    "tests/test_api.py", "scripts/__init__.py",
    "data/.gitkeep", "logs/.gitkeep",
    ".env.example", ".gitignore", "README.md"
]

def main():
    parser = ArgumentParser()
    parser.add_argument("--path", default=".", help="Pasta raiz do projeto")
    root = Path(parser.parse_args().path).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    for folder in DIRECTORIES:
        (root / folder).mkdir(parents=True, exist_ok=True)
    created = skipped = 0
    for name in FILES:
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            skipped += 1
        else:
            target.touch()
            created += 1
    print(f"Estrutura criada em: {root}")
    print(f"Arquivos criados: {created}; existentes preservados: {skipped}")

if __name__ == "__main__":
    main()
